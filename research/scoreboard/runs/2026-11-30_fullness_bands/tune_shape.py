"""Fourth round on the OPEN tracks: the reference tied to the song's own level ("no octave's usual level can be far
under what the others suggest"), which shape of the spectrum it needs, and songs played one after the other.

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-30_fullness_bands/tune_shape.py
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
SHAPES = {"fitted": PRIOR - PRIOR[0], "round": np.array([0., 4, 4, 2, 2, 0, -1, -6]), "flat": np.zeros(8),
          "-3 dB per octave above 80 Hz": np.array([0., 3, 3, 1, 0, -2, -4, -7])}
print("fitted shape (dB against the lowest octave):", np.round(SHAPES["fitted"], 1))


def tied(r, shape, margin):
    return np.maximum(r, np.max(r - shape, axis=1, keepdims=True) + shape - margin)


def report(name, shape, margin, drop, ramp, q=97, half=0, refs=None):
    refs = refs or [t.ref_hist(s, a, q, half) for _, s, a, _, _ in data]
    vals = [t.fullness_of(s, tied(r, shape, margin), a, drop, ramp) for (_, s, a, _, _), r in zip(data, refs)]
    res = t.score(data, vals)
    err = np.mean([np.mean(np.abs(v[::3][:len(tr)] - tr[:len(v[::3])])[l[:len(v[::3])] > -50])
                   for v, (_, _, _, tr, l) in zip(vals, data)])
    sc = res[:, 0]
    print(f"{name} | margin {margin} drop {drop} ramp {ramp} q {q} half {half} | {sc.mean():.2f} | min {sc.min():.0f} | err {err:.3f} | "
          + " ".join(f"{x:.0f}" for x in sc) + f" | lag {res[:, 1].min():.0f}..{res[:, 1].max():.0f}", flush=True)


refs97 = [t.ref_hist(s, a, 97, 0) for _, s, a, _, _ in data]
for name, shape in SHAPES.items():
    for margin in (0, 2, 4, 6, 9, 12):
        for drop in (15, 18, 21):
            report(name, shape, margin, drop, 12, refs=refs97)
print("-- neighbours of one setting (round shape)")
for drop in (15, 16.5, 18):
    for ramp in (0, 6, 12, 18):
        report("round", SHAPES["round"], 4, drop, ramp, refs=refs97)
for q in (90, 95, 99):
    report("round", SHAPES["round"], 4, 16.5, 12, q=q)
for half in (30, 60, 180):
    report("round", SHAPES["round"], 4, 16.5, 12, half=half)

print("-- the ten songs back to back, nothing reset between them (as on the installation)")
joined = np.concatenate([s for _, s, _, _, _ in data])
audible = np.concatenate([a for _, _, a, _, _ in data])
ends = np.cumsum([len(s) for _, s, _, _, _ in data])
for half in (0, 300, 120, 60, 30, 15):
    for order in ("forward", "backward"):
        pieces = list(range(len(data)))[::1 if order == "forward" else -1]
        j = np.concatenate([data[i][1] for i in pieces])
        a = np.concatenate([data[i][2] for i in pieces])
        r = t.ref_hist(j, a, 97, half)
        refs, start = [None] * len(data), 0
        for i in pieces:
            refs[i] = r[start: start + len(data[i][1])]
            start += len(data[i][1])
        for margin, drop in ((4, 16.5), (2, 18)):
            report(f"round, joined {order}", SHAPES["round"], margin, drop, 12, half=half, refs=refs)
