"""Mean z of each clue at the truth's positions 1..4, passage by passage, and how far our beats sit from the truth's."""
from beatlab import *
S = {s["id"]: s for s in load_all()}
for t, cuts in (("15", (52, 100, 114, 138, 163, 212)), ("17", (40, 80, 107, 113, 139, 142, 178, 222)), ("05", (47, 81, 89, 129, 160, 180, 203, 235, 285)), ("03", (119, 142, 172, 211, 253)), ("19", (5, 15, 72))):
    s = S[t]; pos = count(s)
    Z = np.array([np.full(5, np.nan) if z is None else z for z in s["z"]])
    for a, b in zip(cuts, cuts[1:]):
        m = np.flatnonzero((s["bt"] >= a) & (s["bt"] < b) & s["ok"])
        if len(m) < 8: continue
        g = s["g"][m]; near = np.array([np.argmin(abs(s["t"] - x)) for x in s["bt"][m]])
        off = 1000 * (s["t"][near] - s["bt"][m])
        run = (near - s["bp"][m]) % 4
        print(f"{t} {a}-{b}s n={len(m)} our beat minus truth {np.median(off):+.0f} ms (p10 {np.percentile(off, 10):+.0f}, p90 {np.percentile(off, 90):+.0f}); phase(index-truth) {np.bincount(run, minlength=4)} score {np.mean(pos[g] == s['bp'][m]):.2f}")
        for c, n in enumerate(CLUES):
            print(f"     {n:5s}", " ".join(f"{np.nanmean(Z[near[s['bp'][m] == p], c]):+.2f}" if (s['bp'][m] == p).any() else "  -  " for p in (1, 2, 3, 4)))
