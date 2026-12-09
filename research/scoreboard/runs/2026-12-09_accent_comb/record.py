"""Record, on the OPEN tracks only, what production's tempo search sees, one row per arrival tick.

Per tick k (the audio at k / 60 s of the song): y_metric (the onset value appended to odf_buffer, what the comb
reads), the kick stream, the 32 band rises dE, production's tempo B, the octave judge's half flag, effective_bpm.
Output: research/scoreboard/output/accent_comb/<id>.npz (not committed).

    PY research/scoreboard/runs/2026-12-09_accent_comb/record.py
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OUT = REPO / "research" / "scoreboard" / "output" / "accent_comb"


def one(tid):
    sys.path.insert(0, str(REPO))
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener
    from tools.listener_config import build_listener_infos
    T = json.loads((REPO / "research/analyzer_trials/tracks.json").read_text(encoding="utf-8"))
    t = [x for x in T["tracks"] if x["id"] == tid][0]
    mono = load_audio_mono(str(REPO / T["audio_dir"] / t["file"]))
    n = len(mono) // HOP
    y = np.zeros(n); yk = np.zeros(n); rise = np.zeros((n, 32), dtype=np.float32)
    B = np.zeros(n); half = np.zeros(n, dtype=bool); eff = np.zeros(n)
    infos = build_listener_infos()
    infos["fakeDelay"] = 5.0
    with OfflineClock() as clock:
        L = Listener(infos)
        L.dynamic_audio_latency = 0.0
        a = L.analyzer
        for k in range(n):
            step_listener(L, mono, k * HOP, clock)
            y[k] = a.odf_buffer[-1]
            yk[k] = a.kick_odf_buffer[-1]
            rise[k] = a.dE[:32]
            B[k] = a.bpm
            half[k] = a._octave.half
            eff[k] = a.effective_bpm
    np.savez_compressed(OUT / f"{tid}.npz", y=y, yk=yk, rise=rise, B=B, half=half, eff=eff)
    return tid


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    split = json.loads((REPO / "research/scoreboard/split.json").read_text(encoding="utf-8"))
    with Pool(5) as p:
        for tid in p.imap_unordered(one, split["open"]):
            print("recorded", tid, flush=True)
