"""Second search: the same distance with refinements, each judged leave-one-song-out (settings chosen on 9 songs, scored on the 10th).

norm   divide by the usual distance of this song so far (running mean, 30 s)
rearm  after a mark, the distance must first fall under half the limit
"""
import itertools, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from explore import HZ, LEVELS, OPEN, load, score

SETS = {"families": LEVELS[:4], "bands": LEVELS[5:9], "sound": LEVELS[4:], "all": LEVELS, "fam+bands": LEVELS[:4] + LEVELS[5:9], "fam+sound": LEVELS[:4] + LEVELS[4:]}


def distance(x, names, short, long):
    m = np.stack([x[k] for k in names], 1)
    c = np.vstack([np.zeros(m.shape[1]), np.cumsum(m, 0)])
    n, s, l = len(m), int(short * HZ), int(long * HZ)
    i = np.arange(s + 4 * HZ, n); b = i - s; a = np.maximum(0, b - l)
    d = np.zeros(n)
    d[i] = np.linalg.norm((c[i] - c[b]) / s - (c[b] - c[a]) / (b - a)[:, None], axis=1)
    return d


def normed(d):
    out, m = np.zeros_like(d), 0.0
    k = 1 / (30 * HZ); seen = 0
    for i, v in enumerate(d):
        if v > 0:
            seen += 1
            m += max(k, 1 / seen) * (v - m)
            out[i] = v / max(m, 0.05) if seen > 3 * HZ else 0.0
    return out


def picks(d, limit, gap, rearm):
    out, last, armed = [], -1e9, True
    for i, v in enumerate(d):
        if v < 0.5 * limit: armed = True
        if v > limit and i / HZ - last >= gap and (armed or not rearm):
            out.append(i / HZ); last = i / HZ; armed = False
    return out


if __name__ == "__main__":
    data = {k: load(k) for k in OPEN}
    table = {}
    for (name, names), short, long, nrm in itertools.product(SETS.items(), (1.0, 1.5, 2.0), (6, 12, 20), (0, 1)):
        D = {k: distance(v[0], names, short, long) for k, v in data.items()}
        if nrm: D = {k: normed(d) for k, d in D.items()}
        q = np.concatenate(list(D.values())); q = q[q > 0]
        for ql, gap, re in itertools.product((.75, .82, .88, .92, .95), (6, 10, 14), (0, 1)):
            lim = float(np.quantile(q, ql))
            table[(name, short, long, nrm, ql, gap, re)] = [score(picks(D[k], lim, gap, re), data[k][1])["f1"] for k in OPEN]
    keys, F = list(table), np.nan_to_num(np.array(list(table.values())))
    def loo(mask):
        idx = np.flatnonzero(mask); f = F[idx]; got = []
        for j in range(len(OPEN)):
            got.append(f[np.argmax(np.delete(f, j, 1).mean(1)), j])
        return np.mean(got), f.mean(1).max(), keys[idx[f.mean(1).argmax()]], np.sort(f.mean(1))[-20:].mean()
    print("all variants: loo %.3f best %.3f %s top20 %.3f" % loo(np.ones(len(keys), bool)))
    for pos, vals in ((0, SETS), (1, (1.0, 1.5, 2.0)), (2, (6, 12, 20)), (3, (0, 1)), (5, (6, 10, 14)), (6, (0, 1))):
        for v in vals:
            print(("set", "short", "long", "norm", "q", "gap", "rearm")[pos], v, "loo %.3f best %.3f %s top20 %.3f" % loo(np.array([k[pos] == v for k in keys])))
