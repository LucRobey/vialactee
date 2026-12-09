"""Worked moment for FINDINGS.md: the match of each comb with a made-up 5 s onset window.

A slow song at 84 BPM: a hit of strength 1 on each beat and a hit of strength h on each "and" (eighth note).
Prints the judge's match p(x) (best correlation over phases, the faded window as production uses it) at 84 and 168 BPM,
with production's comb and the candidate's (half tooth 0.5), and the 125 BPM preference applied.
"""
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
from music.comb_kernels import build_dense_phase_bank  # noqa: E402
from research.experiments.models.SubBeatCombAudioAnalyzer import metrical_bank  # noqa: E402

M, FPS = 300, 60.0
decay = np.exp(-1.5 * (1.0 - np.arange(M) / (M - 1.0)))


def window(bpm, h):
    y = np.zeros(M)
    tau = 60.0 * FPS / bpm
    t = 3.0
    while t < M:
        y[int(round(t))] += 1.0
        e = t + tau / 2
        if e < M:
            y[int(round(e))] += h
        t += tau
    y = y * decay
    y -= y.mean()
    return y / (np.sqrt(np.dot(y, y)) + 1e-6)


def prior(b):
    return 0.5 + 0.5 * math.exp(-0.5 * ((b - 125.0) / 40.0) ** 2)


for h in (0.0, 0.6, 1.0):
    y = window(84.0, h)
    out = []
    for name, bank in (("production", lambda b: build_dense_phase_bank(b, FPS, M, "triangular", 0.10)),
                       ("candidate", lambda b: metrical_bank(b, FPS, M, 0.5, 0.0))):
        p = {b: float(np.max(bank(float(b)) @ y)) for b in (84, 168)}
        w = {b: p[b] * prior(b) for b in p}
        out.append(f"{name}: p(84)={p[84]:.2f} p(168)={p[168]:.2f} -> with preference {w[84]:.2f} vs {w[168]:.2f}"
                   f" -> {'84' if w[84] > w[168] else '168'}")
    print(f"eighths at strength {h}: " + " | ".join(out))
