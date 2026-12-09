"""The candidate's own code replayed on the recordings, for a few weights around the ones kept. OPEN tracks."""
import itertools
import numpy as np
from multiprocessing import Pool
from lab import *
import research.experiments.models.ChordBarAudioAnalyzer as M
GRID = [(0., .3), (0., .5), (.1, .5), (.2, .3), (.2, .5), (.3, .5), (.4, .5)]
def one(t):
    d = load(t); out = []
    class Rep(M.ChordBarSignal):
        def update(s, *a):
            s.chroma = d["chroma"][s.k]; super().update(*a)
    for wn, wk in GRID:
        M.W_NOTES, M.W_LOW = wn, wk
        out.append(100 * grade(d, replay(d, Rep)[0]))
    return out
if __name__ == "__main__":
    with Pool(10) as p: R = np.array(p.map(one, OPEN))
    for g, v in zip(GRID, R.T): print(f"notes {g[0]} kick {g[1]}: {v.mean():.1f} |", " ".join(f"{t}:{x:.0f}" for t, x in zip(OPEN, v)))
