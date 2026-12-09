"""Record, OPEN tracks only, everything production's bar counter sees, one row per arrival tick, so that it can be
replayed offline exactly: band rises dE, band levels, the front end's chroma, the beats played (is_beat, phase, bpm),
the "half" switch, and the bar_position production gives. Output: research/scoreboard/output/bar_profile/<id>.npz.

    PY research/scoreboard/runs/2026-12-09_bar_profile/record.py
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
OUT = REPO / "research" / "scoreboard" / "output" / "bar_profile"


def one(tid):
    sys.path.insert(0, str(REPO))
    from music import BarPositionSignal as bps
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener
    from tools.listener_config import build_listener_infos
    T = json.loads((REPO / "research/analyzer_trials/tracks.json").read_text(encoding="utf-8"))
    t = [x for x in T["tracks"] if x["id"] == tid][0]
    mono = load_audio_mono(str(REPO / T["audio_dir"] / t["file"]))
    n = len(mono) // HOP + 300          # plus the look-ahead, as the scoreboard does
    rise = np.zeros((n, 32)); level = np.zeros((n, 32)); chroma = np.zeros((n, 12), dtype=np.float32)
    c = {k: np.zeros(n) for k in ("now", "dt", "is_beat", "phase", "bpm", "half", "pos")}
    k = 0
    original = bps.BarPositionSignal.update

    def hook(self, now, dt, rises, levels, is_beat, phase, bpm, signals):
        original(self, now, dt, rises, levels, is_beat, phase, bpm, signals)
        rise[k] = rises[:32]; level[k] = levels[:32]
        p = signals.bar_position
        for key, v in (("now", now), ("dt", dt), ("is_beat", is_beat), ("phase", phase), ("bpm", bpm),
                       ("half", self.half), ("pos", np.nan if p is None else p)):
            c[key][k] = v

    bps.BarPositionSignal.update = hook
    infos = build_listener_infos()
    infos["fakeDelay"] = 5.0
    with OfflineClock() as clock:
        L = Listener(infos)
        L.dynamic_audio_latency = 0.0
        for k in range(n):
            step_listener(L, mono, k * HOP, clock)
            chroma[k] = L.analyzer.ingestion.chroma_values
    np.savez(OUT / f"{tid}.npz", rise=rise, level=level, chroma=chroma, **c)
    return tid


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    split = json.loads((REPO / "research/scoreboard/split.json").read_text(encoding="utf-8"))
    with Pool(5) as p:
        for tid in p.imap_unordered(one, split["open"]):
            print("recorded", tid, flush=True)
