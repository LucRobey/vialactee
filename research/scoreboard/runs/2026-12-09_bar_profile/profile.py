"""Measured bar profiles on the OPEN songs: mean onset of each instrument group at each 1/16 of the truth's bars
(64 points a bar), and mean change of the spectrum / chroma at each beat. Each song's curve is in dB, minus the song's
mean, over its spread (z), so songs weigh the same. Writes profile.json and prints a table."""
import json
import numpy as np
from lab import *

GROUPS = {"kick": [0, 1, 2, 3], "snare": [4, 5, 14, 15, 16], "hat": list(range(22, 32))}
N = 16

def change(x, a, h):
    c = np.vstack([np.zeros(x.shape[1]), np.cumsum(x, 0)])
    a = a.astype(int); h = h.astype(int); n = len(x)
    f = lambda i: c[np.clip(i, 0, n)]
    d = (f(a + h) - f(a)) / h[:, None] - (f(a) - f(a - h)) / h[:, None]
    return d

def profiles(d):
    t = d["bt"] * 60; bp = d["bp"]
    i = np.array([i for i in range(len(t) - 4) if list(bp[i:i+4]) == [1, 2, 3, 4] and d["ok"][i:i+4].all()])
    out = {}
    cols = {}
    from scipy.ndimage import maximum_filter1d
    for g, bs in GROUPS.items():
        cols[g] = maximum_filter1d(10 * np.log10(d["rise"][:, bs].sum(1) + 1e-6), 3)
    for g, c in cols.items():
        b = np.array([np.concatenate([np.interp(t[j+q] + np.arange(N) / N * (t[j+q+1] - t[j+q]), np.arange(len(c)), c) for q in range(4)]) for j in i])
        out[g] = (b.mean(0) - b.mean()) / b.std()
    lev = np.log(d["level"][:, 4:26] + 1e-4)
    chroma = d["chroma"] / (np.linalg.norm(d["chroma"], axis=1, keepdims=True) + 1e-9)
    low = np.log(d["level"][:, :6] + 1e-4)
    for name, x, dm in (("shape", lev, True), ("chroma", chroma, False), ("lowshape", low, True)):
        for nb in (1, 2):
            row = []
            for q in range(4):
                a = np.round(t[i + q]).astype(int); h = np.round(t[i+q+1] - t[i+q]).astype(int) * nb
                v = change(x, a, h)
                if dm: v = v - v.mean(1, keepdims=True)
                row.append(np.linalg.norm(v, axis=1))
            row = np.array(row); out[f"{name}{nb}"] = (row.mean(1) - row.mean()) / row.std()
    return out, len(i)

if __name__ == "__main__":
    res = {}
    for t in OPEN:
        o, n = profiles(load(t)); res[t] = {k: list(np.round(v, 3)) for k, v in o.items()}
        s = " | ".join(f"{g} " + " ".join(f"{o[g][q*N]:+.2f}" for q in range(4)) for g in GROUPS)
        s += " | " + " | ".join(f"{g} " + " ".join(f"{x:+.2f}" for x in o[g]) for g in ("shape1", "shape2", "chroma1", "chroma2", "lowshape1"))
        print(f"{t} {n:3d} bars | {s}")
    mean = {k: list(np.round(np.mean([res[t][k] for t in OPEN], 0), 3)) for k in o}
    for g in GROUPS:
        print(g)
        for q in range(4): print("   beat", q + 1, " ".join(f"{v:+.2f}" for v in mean[g][q*N:(q+1)*N]))
    for k in mean:
        if k not in GROUPS: print(k, mean[k])
    (HERE / "profile.json").write_text(json.dumps({"mean": mean, "songs": res}, indent=1))
