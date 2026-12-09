"""Grid over the few weights that matter, every setting scored on every open song; then "choose on nine songs, score on
the tenth" says what choosing is worth. OPEN tracks."""
import itertools, sys
import numpy as np
from multiprocessing import Pool
from fast import *
def rule(chg, c1, c2, low, g):
    def f(Z):
        B = Z[:, IX["mid"]] + .5 * Z[:, IX["high"]]
        C = chg * Z[:, IX["chg"]] + c1 * Z[:, IX["chroma1"]] + c2 * Z[:, IX["chroma2"]]; L = low * Z[:, IX["low"]]
        return g * np.stack([-B + C + L, B, -B - C, B], 1)
    return f
GRID = list(itertools.product((.4, .7), (0, .2), (0, .2, .4), (.3, .5), (.25, .5, 1.), (.001, .01)))
def one(t):
    s = Song(t)
    return [100 * score(s, track(s, rule(*g[:5]), dict(eps=g[5], cap=12 if g[5] == .01 else 30))) for g in GRID]
if __name__ == "__main__":
    with Pool(10) as p: R = np.array(p.map(one, OPEN))          # songs x settings
    np.save(REC / "grid.npy", R)
    m = R.mean(0); o = np.argsort(-m)
    print("chg c1 c2 low gain eps: mean | songs"); 
    b = GRID.index((.4, 0, 0, .3, 1., .01))
    for i in [b] + list(o[:14]): print(GRID[i], f"{m[i]:.1f} |", " ".join(f"{t}:{v:.0f}" for t, v in zip(OPEN, R[:, i])))
    loo = [R[k, np.argmax(np.delete(R, k, 0).mean(0))] for k in range(10)]
    print("choose on 9, score on the 10th:", f"{np.mean(loo):.1f}", np.round(loo), "production", f"{m[b]:.1f}", "all settings mean", f"{m.mean():.1f}", "best", f"{m.max():.1f}")
    for j, nm in enumerate(("chg", "c1", "c2", "low", "gain", "eps")):
        print(nm, {v: round(float(m[[i for i, g in enumerate(GRID) if g[j] == v]].mean()), 1) for v in sorted({g[j] for g in GRID})})
