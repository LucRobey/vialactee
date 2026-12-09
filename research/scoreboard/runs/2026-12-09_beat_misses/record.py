"""Record, OPEN tracks only, every beat of the planner's fast chain as it reaches BeatPlanner._played_half.

One row per chain beat: tick b (the audio at b / 60 s of the song), period Tb (ticks), f (log10 high-band rise),
the same for the low (bands 0-3), snare (4-5, 14-16) and all-band rises, the running share H of the judge's "half",
production's two running means after the update, and whether production played the beat.
Output: research/scoreboard/output/beat_misses/<id>.npz (not committed).

    PY research/scoreboard/runs/2026-12-09_beat_misses/record.py
"""
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OUT = REPO / "research" / "scoreboard" / "output" / "beat_misses"


def one(tid):
    sys.path.insert(0, str(REPO))
    from music import BeatPlanner as bp
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener
    from tools.listener_config import build_listener_infos
    tracks = json.loads((REPO / "research/analyzer_trials/tracks.json").read_text(encoding="utf-8"))
    t = [x for x in tracks["tracks"] if x["id"] == tid][0]
    mono = load_audio_mono(str(REPO / tracks["audio_dir"] / t["file"]))
    n = len(mono) // HOP
    rise = np.zeros((n, 32), dtype=np.float32)
    rows = []
    original = bp.BeatPlanner._played_half

    def hook(self, b, Tb):
        played = original(self, b, Tb)
        rows.append((b, Tb, float(self._H[b % bp.RING]), float(self._M[0]), float(self._M[1]), self._parity - 1, played))
        return played

    bp.BeatPlanner._played_half = hook
    infos = build_listener_infos()
    infos["fakeDelay"] = 5.0
    with OfflineClock() as clock:
        L = Listener(infos)
        L.dynamic_audio_latency = 0.0
        for k in range(n):
            step_listener(L, mono, k * HOP, clock)
            rise[k] = L.analyzer.dE[:32]
    bands = {"high": list(range(20, 32)), "low": [0, 1, 2, 3], "snare": [4, 5, 14, 15, 16], "all": list(range(32))}
    cols = {}
    a = np.array(rows, dtype=float)
    for name, bs in bands.items():
        s = rise[:, bs].sum(1)
        cols[name] = np.array([math.log10(s[max(0, int(b) - 3):int(b) + 4].max() + 1e-3) for b in a[:, 0]])
    np.savez_compressed(OUT / f"{tid}.npz", b=a[:, 0].astype(int), T=a[:, 1], H=a[:, 2], M0=a[:, 3], M1=a[:, 4],
                        parity=a[:, 5].astype(int), played=a[:, 6].astype(bool), **cols)
    return tid


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    split = json.loads((REPO / "research/scoreboard/split.json").read_text(encoding="utf-8"))
    with Pool(5) as p:
        for tid in p.imap_unordered(one, split["open"]):
            print("recorded", tid, flush=True)
