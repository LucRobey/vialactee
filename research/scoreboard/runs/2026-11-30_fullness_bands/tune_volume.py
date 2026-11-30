"""Third round on the OPEN tracks: what the starting expectation costs when the input volume changes, whether one
tied to the song's own level avoids that, and how much hangs on the eight numbers.

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-30_fullness_bands/tune_volume.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tune_fullness as t                                                       # noqa: E402

data = t.load()
whole = np.array([np.percentile(s, 90, axis=0) for _, s, a, _, _ in data])
PRIOR = np.median(whole, axis=0)
LEVEL = -30.0


def run(name, ref_of, drop=18, ramp=12, gains=(0, -6, -12, -20, 6)):
    """ref_of(running reference, track index) -> reference. A gain moves the sound, silence gate and references alike."""
    out = []
    for g in gains:
        vals = []
        for n, (_, s, a, _, loud) in enumerate(data):
            sg, ag = s + g, a & (loud[np.minimum(np.arange(len(s)) // 3, len(loud) - 1)] + g > -53.0)
            ref = ref_of(t.ref_hist(sg, ag, 97, 0), n)
            vals.append(t.fullness_of(sg, ref, ag, drop, ramp))
        sc = t.score(data, vals)[:, 0]
        out.append(f"{g:+d} dB: {sc.mean():.2f} (worst {sc.min():.0f})")
    print(f"{name} | drop {drop} ramp {ramp} | " + " | ".join(out), flush=True)


for drop in (15, 18):
    run("running percentile alone", lambda r, n: r, drop)
    run("A fixed prior", lambda r, n: np.maximum(r, PRIOR), drop)
    for m in (0, 4, 8):
        # volume-free: the prior's shape, hung on the octave that currently stands highest above it
        run(f"B shape of the prior, margin {m}", lambda r, n: np.maximum(r, np.max(r - PRIOR, axis=1, keepdims=True) + PRIOR - m), drop)
        run(f"C shape, median octave, margin {m}", lambda r, n: np.maximum(r, np.median(r - PRIOR, axis=1, keepdims=True) + PRIOR - m), drop)
    run("A, prior of the other nine tracks", lambda r, n: np.maximum(r, np.median(np.delete(whole, n, 0), axis=0)), drop)
    run("A, round numbers (-30, top octave -36)", lambda r, n: np.maximum(r, np.array([LEVEL] * 7 + [-36.0])), drop)
    for off in (-3, 3):
        run(f"A, prior moved {off} dB", lambda r, n: np.maximum(r, PRIOR + off), drop)
    run("D prior only, nothing learned from the song", lambda r, n: np.broadcast_to(PRIOR, r.shape), drop)
