"""Facts for the proposal, measured on the OPEN tracks only (needs a `cycle grade` of the candidate first):
delay, the part of the 0..1 scale that is used (production against candidate), how quiet and loud songs rank, where
the level read is farthest from the truth, and the cost of the candidate's own code per tick.

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-30_loudness_bands/open_facts.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from research.scoreboard import grade                    # noqa: E402

RUN = Path(__file__).resolve().parent
OUT = REPO / "research" / "scoreboard" / "output"
NAMES = ("MultiBandOnsetAudioAnalyzer", "BandLoudnessAudioAnalyzer")


def main() -> None:
    scores = json.loads((RUN / "open_scores.json").read_text(encoding="utf-8"))
    for model in NAMES:
        cells = scores["models"][model]
        print(model, "delay in ms per track:", [cells[t]["signals"]["loudness"]["detail"]["lag_ms"] for t in sorted(cells)])
    every = {m: [] for m in NAMES}
    medians = {m: [] for m in NAMES}
    truth_medians, error = [], []
    for t in sorted(scores["models"][NAMES[1]]):
        truth = np.load(REPO / "research" / "truth" / "tracks" / f"{t}.curves.npz")["loud_db"]
        for model in NAMES:
            v = np.load(OUT / model / f"{t}.npz")["loudness"].astype(float)
            m = min(len(v) // 3, len(truth))
            x = v[: 3 * m: 3]
            keep = (truth[:m] > -50.0) & np.isfinite(x)
            every[model].append(x[keep])
            medians[model].append(float(np.median(x[keep])))
        err = np.abs(-50.0 + 45.0 * x[keep] - truth[:m][keep])
        error.append(err)
        truth_medians.append(float(np.median(truth[:m][keep])))
        print(f"{t}: candidate typically {np.median(err):.1f} dB from the truth, 95% within {np.percentile(err, 95):.1f} dB")
    print(f"all open tracks: typically {np.median(np.concatenate(error)):.2f} dB, 95% within {np.percentile(np.concatenate(error), 95):.2f} dB")
    rank = lambda a: np.argsort(np.argsort(a))
    for model in NAMES:
        x = np.concatenate(every[model])
        print(f"{model}: values while audible, 5% {np.percentile(x, 5):.2f}, middle {np.median(x):.2f}, 95% {np.percentile(x, 95):.2f}, "
              f"over 0.9: {100 * np.mean(x > 0.9):.1f}%, at 0: {100 * np.mean(x <= 0):.2f}%")
        print(f"  ranking of the songs from quietest to loudest against truth: {np.corrcoef(rank(medians[model]), rank(truth_medians))[0, 1]:.2f}")
    print("truth middle level per song (dB):", np.round(truth_medians, 1).tolist())

    from music.AudioIngestion import AudioIngestion
    from music.MusicSignals import MusicSignals
    from research.experiments.models.BandLoudnessAudioAnalyzer import BandLoudness
    from tools.listener_config import build_listener_infos
    ing = AudioIngestion(build_listener_infos())
    ing.process_raw_audio(np.random.default_rng(0).normal(0, 0.1, 4096))
    part, record = BandLoudness(ing, 5.0), MusicSignals()
    n = 200_000
    start = time.perf_counter()
    for k in range(n):
        part.update(k / 60.0, 1.0 / 60.0, record)
    print(f"cost of the candidate's own code on this PC: {1e6 * (time.perf_counter() - start) / n:.1f} microseconds per tick")


if __name__ == "__main__":
    main()
