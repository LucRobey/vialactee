"""Tempo over time on one OPEN track, production against the candidate (env knobs SBC_* apply).

PY research/scoreboard/runs/2026-12-09_subbeat_comb/probe.py <open track id> [every_s]
Prints every few seconds of song time: the analyzer's tempo B, the octave judge's half flag, the planner's share H,
and the mean interval of the beats played in that stretch, for both models; and the truth's tempo there.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from music.api import Listener  # noqa: E402
from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener  # noqa: E402
from tools.listener_config import build_listener_infos  # noqa: E402
from research.experiments.models.SubBeatCombAudioAnalyzer import SubBeatCombAudioAnalyzer  # noqa: E402

tid = sys.argv[1]
every = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
split = json.loads((REPO / "research/scoreboard/split.json").read_text(encoding="utf-8"))
assert tid in split["open"], "open tracks only"
T = json.loads((REPO / "research/analyzer_trials/tracks.json").read_text(encoding="utf-8"))
t = [x for x in T["tracks"] if x["id"] == tid][0]
truth = json.loads((REPO / f"research/truth/tracks/{tid}.json").read_text(encoding="utf-8"))
tb = np.array([b["t"] for b in truth["beats"] if b["main"]])
mono = load_audio_mono(str(REPO / T["audio_dir"] / t["file"]))
lead = 300
n = len(mono) // HOP


def run(cls):
    infos = build_listener_infos()
    infos["fakeDelay"] = 5.0
    rows, beats = [], []
    with OfflineClock() as clock:
        L = Listener(infos, analyzer_class=cls)
        L.dynamic_audio_latency = 0.0
        a = L.analyzer
        for k in range(n + lead):
            step_listener(L, mono, k * HOP, clock)
            if k >= lead and L.signals.beat:
                beats.append((k - lead) / 60.0)
            if k % int(every * 60) == 0:
                H = float(a._beats._H[k % len(a._beats._H)]) if hasattr(a._beats, "_H") else 0.0
                rows.append((k / 60.0, float(a.bpm), bool(a._octave.half), H))
    return rows, np.array(beats)


P = run(None)
C = run(SubBeatCombAudioAnalyzer)
print(f"{t['file'][:30]}   (arrival-time tempo B; beats played over the stretch at speaker time)")
print("  time | truth | prod B half H  beats | cand B half H  beats")
for (ts, b1, h1, H1), (_, b2, h2, H2) in zip(P[0], C[0]):
    lo, hi = ts - 5.0, ts - 5.0 + every       # the stretch the speakers play now, heard 5 s ago
    tt = tb[(tb >= ts) & (tb < ts + every)]
    tr = 60.0 / np.median(np.diff(tt)) if len(tt) > 2 else float("nan")
    def bp(bs):
        x = bs[(bs >= ts) & (bs < ts + every)]
        return 60.0 / np.median(np.diff(x)) if len(x) > 2 else float("nan")
    print(f"{ts:6.1f} | {tr:5.1f} | {b1:6.1f} {'H' if h1 else '.'} {H1:4.2f} {bp(P[1]):6.1f} | {b2:6.1f} {'H' if h2 else '.'} {H2:4.2f} {bp(C[1]):6.1f}")

