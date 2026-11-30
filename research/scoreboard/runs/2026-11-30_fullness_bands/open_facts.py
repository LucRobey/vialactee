"""Facts for the proposal, measured on the OPEN tracks only (needs a `cycle grade` of the candidate first):
delay, how far the value is from the truth, what it says when the truth says sparse or full, the first 30 s of a
song, the silences, how a plain loudness would do instead, and the cost of the candidate's own code per tick.

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-30_fullness_bands/open_facts.py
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
NAME = "BandFullnessAudioAnalyzer"
OPEN_IDS = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))["open"]


def main() -> None:
    cells = json.loads((RUN / "open_scores.json").read_text(encoding="utf-8"))["models"][NAME]
    print("delay in ms per track:", [cells[t]["signals"]["fullness"]["detail"]["lag_ms"] for t in sorted(cells)])
    said, true, early, loud_stand_in, silent_values, first, later = [], [], [], [], [], [], []
    for t in OPEN_IDS:
        with np.load(REPO / "research" / "truth" / "tracks" / f"{t}.curves.npz") as z:
            truth, loud = z["fullness"].astype(float), z["loud_db"]
        with np.load(OUT / NAME / f"{t}.npz") as z:
            v = z["fullness"].astype(float)
            level = z["loudness"].astype(float)
        m = min(len(v) // 3, len(truth))
        x = grade.centred_ticks(v, 3, m).mean(axis=1)
        keep = (loud[:m] > -50.0) & np.isfinite(x)
        said.append(x[keep])
        true.append(truth[:m][keep])
        gap = np.abs(x - truth[:m])
        start = np.arange(m) < 30 * 20
        first.append(gap[keep & start])
        later.append(gap[keep & ~start])
        silent_values.append(x[(loud[:m] <= -50.0) & np.isfinite(x)])
        loud_stand_in.append(100 * grade.follow_score(level, 60.0, truth, 20.0, loud > -50.0)["corr"])
        print(f"{t}: mean gap {gap[keep].mean():.3f}, first 30 s {gap[keep & start].mean():.3f}, "
              f"empty until {np.argmax(np.isfinite(v)) / 60.0:.2f} s")
    x, y = np.concatenate(said), np.concatenate(true)
    gap = np.abs(x - y)
    print(f"all open tracks, audible: mean gap {gap.mean():.3f}, middle {np.median(gap):.3f}, 95% within {np.percentile(gap, 95):.3f}")
    print(f"first 30 s of a song: mean gap {np.concatenate(first).mean():.3f}; after: {np.concatenate(later).mean():.3f}")
    for name, pick in (("truth full (1.0)", y >= 0.99), ("truth 0.625 to 0.875", (y > 0.6) & (y < 0.9)),
                       ("truth half or less", y <= 0.5)):
        print(f"{name}: {100 * pick.mean():.0f}% of the time; the candidate says middle {np.median(x[pick]):.2f} "
              f"(8 in 10 between {np.percentile(x[pick], 10):.2f} and {np.percentile(x[pick], 90):.2f})")
    s = np.concatenate(silent_values)
    print(f"where the truth calls the mix silent: {len(s) / 20.0:.0f} s, candidate says 0 for {100 * np.mean(s <= 0):.0f}% of it, "
          f"mean {s.mean() if len(s) else float('nan'):.2f}")
    print(f"the `loudness` signal used as fullness: {np.mean(loud_stand_in):.1f} "
          f"(worst {np.min(loud_stand_in):.0f}, best {np.max(loud_stand_in):.0f})")

    from music.AudioIngestion import AudioIngestion
    from music.MusicSignals import MusicSignals
    sys.path.insert(0, str(RUN))
    from candidate_as_graded import BandFullness       # the candidate file is now an empty subclass
    from tools.listener_config import build_listener_infos
    ing = AudioIngestion(build_listener_infos())
    ing.process_raw_audio(np.random.default_rng(0).normal(0, 0.1, 4096))
    part, record = BandFullness(ing, 5.0), MusicSignals()
    n = 100_000
    start_t = time.perf_counter()
    for k in range(n):
        part.update(k / 60.0, 1.0 / 60.0, record)
    print(f"cost of the candidate's own code on this PC: {1e6 * (time.perf_counter() - start_t) / n:.1f} microseconds per tick")


if __name__ == "__main__":
    main()
