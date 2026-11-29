"""Second step of the tuning, OPEN tracks only: which ticks to average around the instant, and the 0..1 scale.

Run after `tune_brightness.py capture`, from the repository root:
    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-29_brightness_bands/timing_and_scale.py
"""
from __future__ import annotations

import numpy as np

from tune_brightness import FPS, OPEN_IDS, centres_hz, load, show

from research.scoreboard import grade

data = load()
c = centres_hz(32)
x, use = np.log2(c), c <= 16000.0


def sums(bands, widths):
    w = widths[use] * bands[:, use] ** 2
    return w @ x[use], w.sum(axis=1)


def shifted(v, first, last):
    """Mean of v over the ticks [k + first, k + last] (positive = future, which the look-ahead provides)."""
    out = np.zeros(len(v))
    for o in range(first, last + 1):
        out += np.roll(v, -o)
    return out / (last - first + 1)


def run(first, last, energy):
    per, lags = [], []
    for _, bands, widths, truth, ok in data:
        num, den = sums(bands, widths)
        if energy:      # average the energy first: a loud tick counts more
            est = shifted(num, first, last) / np.maximum(shifted(den, first, last), 1e-12)
        else:           # average the positions
            est = shifted(num / np.maximum(den, 1e-12), first, last)
        res = grade.follow_score(est, FPS, truth, 20.0, ok)
        per.append(res["corr"])
        lags.append(res["lag_ms"])
    return float(np.mean(per)), per, float(np.median(lags))


for first, last in ((0, 0), (-1, -1), (-2, -2), (-1, 0), (-2, 0), (-1, 1), (-2, 1), (-2, 2), (-3, 1), (-3, 3), (-4, 2)):
    for energy in (False, True):
        show(f"ticks {first:+d}..{last:+d}, {'energy' if energy else 'positions'} averaged", run(first, last, energy))

est, tracks = [], []
for tid, bands, widths, _, ok in data:
    num, den = sums(bands, widths)
    e = shifted(num / np.maximum(den, 1e-12), -2, 0)[::3]
    m = min(len(e), len(ok))
    est.append(e[:m][ok[:m]])
    tracks.append(tid)
everything = np.concatenate(est)
print("\nestimate, audible ticks, percentiles 1/5/50/95/99 (Hz):", np.round(2 ** np.percentile(everything, [1, 5, 50, 95, 99])).astype(int))
for lo, hi in ((100, 3200), (100, 4000), (100, 6400), (150, 3000)):
    a, b = np.log2(lo), np.log2(hi)
    v = (everything - a) / (b - a)
    scores = []
    for _, bands, widths, truth, ok in data:
        num, den = sums(bands, widths)
        e = np.clip((shifted(num / np.maximum(den, 1e-12), -2, 0) - a) / (b - a), 0, 1)
        scores.append(grade.follow_score(e, FPS, truth, 20.0, ok)["corr"])
    print(f"scale {lo}..{hi} Hz: score {100 * np.mean(scores):.1f}, at 0: {100 * np.mean(v <= 0):.1f}%, at 1: {100 * np.mean(v >= 1):.1f}%, "
          f"median {np.median(v):.2f}, 5%..95% {np.percentile(v, 5):.2f}..{np.percentile(v, 95):.2f}")
print("median value per track (scale 100..4000 Hz):",
      " ".join(f"{t}:{np.clip((np.median(e) - np.log2(100)) / np.log2(40), 0, 1):.2f}" for t, e in zip(tracks, est)))
