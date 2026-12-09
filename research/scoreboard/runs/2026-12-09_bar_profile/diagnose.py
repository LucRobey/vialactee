"""1. does the offline replay equal production? 2. how are the wrong counts wrong? 3. the ceiling of a recount on our beats."""
import numpy as np
from multiprocessing import Pool
from lab import *

def one(t):
    d = load(t); rows, pos = beats_counted(d)
    np.save(REC / f"beats_{t}.npy", rows)
    same = np.mean((pos == d["pos"]) | (np.isnan(pos) & np.isnan(d["pos"])))
    i = np.clip(np.round(d["bt"] * 60).astype(int), 0, d["n"] - 1) + LEAD
    k = d["ok"]; e = (pos[i][k] - d["bp"][k]) % 4
    err = [np.mean(e == v) for v in range(4)]
    # ceiling: per 16 truth beats, best fixed offset added to our running count
    idx = np.searchsorted(rows[:, 0], i, side="right") - 1
    st = np.where(rows[:, 3] < 0, 1, rows[:, 3]); cum = np.cumsum(st)
    half = rows[:, 4] > 0
    good = 0
    for b in range(0, len(i), 16):
        m = np.arange(b, min(b + 16, len(i))); m = m[k[m] & (idx[m] >= 0)]
        if len(m): 
            c4 = max(np.mean((cum[idx[m]] + o) % 4 + 1 == d["bp"][m]) for o in range(4))
            c8 = max(np.mean(((cum[idx[m]] + o) // 2) % 4 + 1 == d["bp"][m]) for o in range(8)) if half[idx[m]].mean() > .5 else 0
            good += max(c4, c8) * len(m)
    return t, same, grade(d, d["pos"]), err, good / k.sum(), k.sum(), half.mean()

if __name__ == "__main__":
    with Pool(10) as p:
        R = p.map(one, OPEN)
    for t, s, g, e, c, n, h in R:
        print(f"{t} replay same {100*s:5.1f}%  score {100*g:5.1f}  +1 {100*e[1]:3.0f}  2 off {100*e[2]:3.0f}  -1 {100*e[3]:3.0f}  ceiling/16 beats {100*c:5.1f}  checked beats {n}  half {100*h:3.0f}%")
    print("mean", 100*np.mean([r[2] for r in R]), "ceiling", 100*np.mean([r[4] for r in R]), "errors", 100*np.mean([r[3] for r in R], 0))
