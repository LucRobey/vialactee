"""Last offline round on the OPEN tracks: the flat form (no number per octave) around the values chosen for the
candidate, alone and with the songs back to back, and at other input volumes.

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-11-30_fullness_bands/tune_final.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tune_fullness as t                                                       # noqa: E402

data = t.load()
cuts = np.cumsum([len(s) for _, s, _, _, _ in data])[:-1]


def run(q, half, margin, drop, ramp, joined=False, gain=0.0):
    songs = []
    for _, s, _, _, loud in data:
        heard = loud[np.minimum(np.arange(len(s)) // 3, len(loud) - 1)] + gain > -53.0
        songs.append((s + gain, heard))
    if joined:
        refs = np.split(t.ref_hist(np.concatenate([s for s, _ in songs]), np.concatenate([a for _, a in songs]), q, half), cuts)
    else:
        refs = [t.ref_hist(s, a, q, half) for s, a in songs]
    vals = [t.fullness_of(s, np.maximum(r, r.max(axis=1, keepdims=True) - margin), a, drop, ramp)
            for (s, a), r in zip(songs, refs)]
    res = t.score(data, vals)
    print(f"q {q} half {half} margin {margin} drop {drop} ramp {ramp} joined {int(joined)} gain {gain:+.0f} | "
          f"{res[:, 0].mean():.2f} | min {res[:, 0].min():.0f} | " + " ".join(f"{x:.0f}" for x in res[:, 0])
          + f" | lag {res[:, 1].min():.0f}..{res[:, 1].max():.0f}", flush=True)


CHOSEN = dict(q=95, half=60, margin=6, drop=18, ramp=12)
for joined in (False, True):
    run(**CHOSEN, joined=joined)
    for key, values in (("q", (90, 97)), ("half", (30, 180)), ("margin", (4, 9)), ("drop", (15, 21)), ("ramp", (6, 18))):
        for v in values:
            run(**{**CHOSEN, key: v}, joined=joined)
for gain in (6, -12, -20):
    run(**CHOSEN, gain=gain)
print("-- the candidate's own settings (97th percentile): alone and back to back, at other volumes")
FINAL = {**CHOSEN, "q": 97}
for gain in (0, 6, -6, -12, -20):
    run(**FINAL, gain=gain)
for gain in (0, -12, -20):
    run(**FINAL, joined=True, gain=gain)
