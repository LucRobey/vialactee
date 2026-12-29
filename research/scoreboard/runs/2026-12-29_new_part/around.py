"""How the chosen rule reacts when each constant moves (10 open songs)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from explore import LEVELS, OPEN, load, score
from explore2 import distance, normed, picks

data = {k: load(k) for k in OPEN}
def run(short=1.5, long=6, lim=2.0, gap=10, names=LEVELS, show=False):
    r = [score(picks(normed(distance(data[k][0], names, short, long)), lim, gap, 1), data[k][1]) for k in OPEN]
    m = [np.nanmean([q[c] for q in r]) for c in ("f1", "found", "right", "n_est", "offset_ms")]
    ear = np.nanmean([r[OPEN.index(k)]["f1"] for k in ("05", "13", "17")])
    print(f"short {short} long {long} lim {lim} gap {gap}: f1 {m[0]:.3f} found {m[1]:.2f} right {m[2]:.2f} marks/song {m[3]:.1f} late {m[4]:.0f} ms, ear songs {ear:.2f}")
    if show:
        for k, q in zip(OPEN, r): print("  ", k, {a: round(b, 2) for a, b in q.items()})
for lim in (1.4, 1.6, 1.8, 1.9, 2.0, 2.1, 2.2, 2.4, 2.7): run(lim=lim)
for s in (1.2, 1.35, 1.65, 1.8, 2.0): run(short=s)
for l in (4, 5, 7, 8, 10): run(long=l)
for g in (6, 8, 12, 14): run(gap=g)
run(show=True)
for drop in LEVELS: print("without", drop, end=" "); run(names=[n for n in LEVELS if n != drop])
