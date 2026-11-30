"""Second round on the OPEN tracks: wider settings, and a starting expectation of how loud each octave usually is.

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-30_fullness_bands/tune_prior.py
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
print("usual loud level of each octave (dB): median", np.round(PRIOR, 1), "\n lowest track", np.round(whole.min(0), 1),
      "\n highest track", np.round(whole.max(0), 1))


def report(name, refs, drop, ramp, floor=-75.0, gain_db=0.0):
    vals = [t.fullness_of(s + gain_db, r, a, drop, ramp, floor) for (_, s, a, _, _), r in zip(data, refs)]
    sc = t.score(data, vals)[:, 0]
    err = np.mean([np.mean(np.abs(v[::3][:len(tr)] - tr[:len(v[::3])])[l[:len(v[::3])] > -50])
                   for v, (_, _, _, tr, l) in zip(vals, data)])
    print(f"{name} | drop {drop} ramp {ramp} floor {floor} gain {gain_db} | {sc.mean():.2f} | min {sc.min():.0f} | err {err:.3f} | "
          + " ".join(f"{x:.0f}" for x in sc), flush=True)


bases = {f"peak {f}": [t.ref_peak(s, a, f) for _, s, a, _, _ in data] for f in (0.0, 0.03, 0.1, 0.2)}
bases.update({f"pct {q}": [t.ref_hist(s, a, q, 0) for _, s, a, _, _ in data] for q in (97, 99)})
print("-- no prior")
for name, refs in bases.items():
    for drop in (15, 18):
        for ramp in (12, 18, 24):
            report(name, refs, drop, ramp)
    for floor in (-65.0, -55.0):
        report(name, refs, 15, 12, floor)
print("-- reference never under the prior minus a margin")
for name, refs in bases.items():
    for margin in (0, 4, 8, 12):
        low = [np.maximum(r, PRIOR - margin) for r in refs]
        for drop in (15, 18):
            report(f"{name}, margin {margin}", low, drop, 12)
