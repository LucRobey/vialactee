"""Which clues tell beat 1 from beat 3 (and 1/3 from 2/4)? Each clue measured at the truth's beats, z-scored in the song;
d13 = mean at 1 minus mean at 3, dodd = mean at 1,3 minus mean at 2,4. OPEN tracks."""
from fast import *
from scipy.ndimage import maximum_filter1d
def clues(d):
    t = d["bt"] * 60; a = np.round(t).astype(int); h = np.clip(np.round(np.gradient(t)), 12, 60).astype(int)
    r, lev = d["rise"], np.log(d["level"] + 1e-4); n = len(r)
    ch = d["chroma"] / (np.linalg.norm(d["chroma"], axis=1, keepdims=True) + 1e-9)
    cum = lambda x: np.vstack([np.zeros(x.shape[1]), np.cumsum(x, 0)])
    Cs, Cc, Cl = cum(lev[:, 4:26]), cum(ch), cum(lev)
    def mean(C, i, j): i, j = np.clip(i, 0, n), np.clip(j, 0, n); return (C[j] - C[i]) / np.maximum(1, j - i)[:, None]
    o = {}
    for nb in (1, 2, 4, 8):
        for nm, C, dm in (("shape", Cs, 1), ("chroma", Cc, 0)):
            v = mean(C, a, a + nb * h) - mean(C, a - nb * h, a)
            if dm: v = v - v.mean(1, keepdims=True)
            o[f"{nm}{nb}"] = np.linalg.norm(v, axis=1)
    for g, bs in (("low", range(0, 4)), ("bass", range(1, 6)), ("mid", range(8, 20)), ("high", range(20, 32))):
        bs = list(bs)
        o[g + "_hit"] = maximum_filter1d(db(r[:, bs].sum(1)), 7)[np.clip(a, 0, n - 1)]
        L = Cl[:, bs]
        o[g + "_lev"] = mean(L, a, a + h).mean(1)
        o[g + "_jump"] = (mean(L, a, a + h) - mean(L, a - h, a)).mean(1)
        o[g + "_jump4"] = (mean(L, a, a + h) - mean(L, a - 4 * h, a)).mean(1)
    k = d["ok"]
    return {c: np.array([((v[k] - v[k].mean()) / v[k].std())[d["bp"][k] == p].mean() for p in (1, 2, 3, 4)]) for c, v in o.items()}
R = {t: clues(load(t)) for t in OPEN}
print("clue         d13 per song (01 03 05 07 09 11 13 15 17 19)                       mean  songs>0 |  d(odd-even) mean, songs>0")
for c in R["01"]:
    x = np.array([R[t][c][0] - R[t][c][2] for t in OPEN]); y = np.array([R[t][c][[0, 2]].mean() - R[t][c][[1, 3]].mean() for t in OPEN])
    print(f"{c:11s} " + " ".join(f"{v:+.2f}" for v in x) + f"   {x.mean():+.2f} {sum(x > 0):2d}  | {y.mean():+.2f} {sum(y > 0):2d}")
