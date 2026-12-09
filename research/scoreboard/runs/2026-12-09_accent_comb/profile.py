"""The accent profile of the open songs: the mean onset value at each position within the truth's beats and bars.

Inputs: the recording of record.py (y_metric per arrival tick; the audio at tick k is the song at k / 60 s) and the
truth's main beats (time, bar position). Every value is divided by the song's mean onset over its beats, so loud and
quiet songs weigh the same. For each beat i (from t_i to t_i+1), the onset is read at N positions
t_i + (j + 0.5 * 0) / N * (t_i+1 - t_i), j = 0..N-1, by linear interpolation in the tick curve, after a shift of LAG
ticks (found as the shift that makes the beat position the largest).

    PY research/scoreboard/runs/2026-12-09_accent_comb/profile.py [N]
Writes profile.json (beat and bar profiles, mean over songs and per song) in the run folder.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
REC = REPO / "research" / "scoreboard" / "output" / "accent_comb"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 16
split = json.loads((REPO / "research/scoreboard/split.json").read_text(encoding="utf-8"))


def load(tid):
    z = np.load(REC / f"{tid}.npz")
    tr = json.loads((REPO / f"research/truth/tracks/{tid}.json").read_text(encoding="utf-8"))
    beats = [b for b in tr["beats"] if b["main"] and not b.get("no_beat")]
    return z, beats


def read(curve, times, lag):
    x = np.asarray(times) * 60.0 + lag
    return np.interp(x, np.arange(len(curve)), curve)


def beat_profile(curve, beats, lag, n):
    t = np.array([b["t"] for b in beats])
    rows = []
    for i in range(len(t) - 1):
        d = t[i + 1] - t[i]
        if d <= 0 or d > 2.0:
            continue
        rows.append(read(curve, t[i] + np.arange(n) / n * d, lag))
    return np.mean(rows, axis=0), len(rows)


def bar_profile(curve, beats, lag, n):
    t = np.array([b["t"] for b in beats])
    bp = [b.get("bar_pos") for b in beats]
    rows = []
    for i in range(len(t) - 4):
        if bp[i] != 1 or bp[i + 1] != 2 or bp[i + 2] != 3 or bp[i + 3] != 4:
            continue
        for q in range(4):
            pass
        seg = []
        for q in range(4):
            d = t[i + q + 1] - t[i + q]
            seg.append(read(curve, t[i + q] + np.arange(n) / n * d, lag))
        rows.append(np.concatenate(seg))
    return (np.mean(rows, axis=0), len(rows)) if rows else (None, 0)


out = {"N": N, "songs": {}}
allb, allbar = [], []
for tid in split["open"]:
    z, beats = load(tid)
    y = z["y"]
    tb = [b["t"] for b in beats]
    norm = float(np.mean(read(y, tb, 0.0))) + 1e-9
    best = max(range(-6, 7), key=lambda L: float(np.mean(read(y, tb, L))))
    prof, nb = beat_profile(y / norm, beats, best, N)
    bar, nbar = bar_profile(y / norm, beats, best, N)
    out["songs"][tid] = {"lag": best, "beats": nb, "bars": nbar, "beat": list(np.round(prof / prof[0], 3)),
                         "bar": None if bar is None else list(np.round(bar / bar[0], 3))}
    allb.append(prof / prof[0])
    if bar is not None:
        allbar.append(bar / bar[0])
    print(f"{tid} lag {best:+d} ticks, {nb} beats, {nbar} bars | beat profile: "
          + " ".join(f"{v:.2f}" for v in prof / prof[0]))
mb = np.mean(allb, axis=0)
mbar = np.mean(allbar, axis=0)
out["beat"] = list(np.round(mb, 3))
out["bar"] = list(np.round(mbar, 3))
print("MEAN beat profile (position j/N of the beat, 1 = on the beat):")
print("  " + " ".join(f"{v:.2f}" for v in mb))
print("MEAN bar profile, beat starts at 1, 2, 3, 4:")
for q in range(4):
    print(f"  beat {q + 1}: " + " ".join(f"{v:.2f}" for v in mbar[q * N:(q + 1) * N]))
(HERE / "profile.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
