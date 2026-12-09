"""Shared tools of the run: load the recordings and the truth, replay the bar counter, grade it. OPEN tracks only.

The recording (record.py) has one row per arrival tick k; speaker frame i = k - 300. The grade is the scoreboard's:
at frame round(60 t) of every main truth beat outside no-beat stretches whose bar_pos may grade, equal or not."""
import json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from music import BarPositionSignal as bps  # noqa: E402

REC = REPO / "research/scoreboard/output/bar_profile"
OPEN = json.loads((REPO / "research/scoreboard/split.json").read_text(encoding="utf-8"))["open"]
MAY = ("H", "A", "M2", "X")
LEAD = 300


def load(tid):
    with np.load(REC / f"{tid}.npz") as z:
        d = {k: z[k] for k in z.files}
    tr = json.loads((REPO / f"research/truth/tracks/{tid}.json").read_text(encoding="utf-8"))
    B = [b for b in tr["beats"] if b["main"] and not b["no_beat"]]
    d["bt"] = np.array([b["t"] for b in B])
    d["bp"] = np.array([b["bar_pos"] or 0 for b in B])
    d["ok"] = np.array([(b["bar_pos"] or 0) > 0 and b["bar_pos_level"] in MAY for b in B])
    d["id"] = tid
    d["n"] = len(d["now"]) - LEAD
    return d


def grade(d, pos):
    """pos: value per arrival tick."""
    est = pos[LEAD:]
    i = np.clip(np.round(d["bt"] * 60).astype(int), 0, len(est) - 1)
    k = d["ok"] & np.isfinite(est[i])
    return float(np.mean(est[i][k] == d["bp"][k]))


class Sig:
    bar_position = None


def replay(d, cls=bps.BarPositionSignal, hook=None):
    s = cls(5.0)
    if hook:
        hook(s)
    out = np.full(len(d["now"]), np.nan)
    sg = Sig()
    for k in range(len(out)):
        s.half = bool(d["half"][k])
        s.k = k
        s.update(d["now"][k], d["dt"][k], d["rise"][k], d["level"][k], bool(d["is_beat"][k]), d["phase"][k], d["bpm"][k], sg)
        if sg.bar_position is not None:
            out[k] = sg.bar_position
    return out, s


def beats_counted(d):
    """The beats the counter counts: rows (tick the count switches, arrival index a, h, gap ratio step, half)."""
    rows = []

    def hook(s):
        orig, mv, ft = s._beat, s._move, s._features
        st = {}
        def features(a, h):
            if "a" not in st: st["a"], st["h"] = a, h
            return ft(a, h)
        def beat(now, ahead):
            st.clear()
            last = s._last; new = last is None or now + ahead - last > bps.RESET_S
            orig(now, ahead)
            g = s._gaps[(s._ngaps - 1) % bps.N_GAPS] if not new else np.nan
            m = min(s._ngaps, bps.N_GAPS); ibi = np.clip(np.median(s._gaps[:m]), 12, 60) if m else 30.0
            r = g / ibi
            step = -1 if new else (0 if r < bps.INSERT_R else (2 if r > bps.SKIP_R else 1))
            rows.append((s.k, st["a"], ibi, step, s.half))
        s._features, s._beat = features, beat
    pos, _ = replay(d, hook=hook)
    return np.array(rows), pos
