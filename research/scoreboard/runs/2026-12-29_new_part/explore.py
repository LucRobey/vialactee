"""Offline search for a rule that hears a new part, on the recordings of the main analyzer (10 open songs only).

At every moment: how far is the sound of the last SHORT seconds from the sound of the LONG seconds before them?
Distance = root of the summed squares over the levels the analyzer already gives (one unit = one part in `UNIT` of the 0..1 scale).
A new part is announced when the distance peaks above a limit, at most once every GAP seconds.
"""
import itertools, json, sys
import numpy as np
from research.scoreboard import grade

OPEN = [f"{i:02d}" for i in range(1, 21, 2)]
HZ = 10
LEVELS = ("drums_level", "bass_level", "vocal_level", "other_level", "loudness", "band_sub", "band_bass", "band_mid", "band_high", "brightness", "fullness")


def load(tid, folder="MultiBandOnsetAudioAnalyzer"):
    z = np.load(f"research/scoreboard/output/{folder}/{tid}.npz", allow_pickle=True)
    t = json.load(open(f"research/truth/tracks/{tid}.json", encoding="utf-8"))
    step = 60 // HZ
    n = len(z["beat"]) // step
    col = lambda k: np.nan_to_num(z[k][: n * step].astype(float)).reshape(n, step).mean(1)
    x = {k: col(k) for k in LEVELS}
    items = t["sections"]["items"]
    return x, items, grade.rising_edges(z["section_change"], 60.0)


def score(est, items):
    return grade.event_score(est, [i["t"] for i in items], 2.0, [i["level"] != "W" for i in items])


def distance(x, names, short, long):
    m = np.stack([x[k] for k in names], 1)
    c = np.vstack([np.zeros(m.shape[1]), np.cumsum(m, 0)])
    n, s, l = len(m), int(short * HZ), int(long * HZ)
    d = np.zeros(n)
    for i in range(s + 4 * HZ, n):                       # at least 4 s of music to compare with
        b = i - s
        a = max(0, b - l)
        d[i] = np.linalg.norm((c[i] - c[b]) / s - (c[b] - c[a]) / (b - a))
    return d


def picks(d, limit, gap):
    """First tick over the limit; then deaf for `gap` seconds."""
    out, last = [], -1e9
    for i in np.flatnonzero(d > limit):
        t = i / HZ
        if t - last >= gap:
            out.append(t); last = t
    return out


def mean_f1(D, items, limit, gap):
    r = [score(picks(D[k], limit, gap), items[k]) for k in D]
    f = np.array([q["f1"] for q in r])
    return np.nanmean(f), np.nanmean([q["found"] for q in r]), np.nanmean([q["right"] for q in r]), f


if __name__ == "__main__":
    data = {k: load(k) for k in OPEN}
    items = {k: v[1] for k, v in data.items()}
    r = {k: score(v[2], v[1]) for k, v in data.items()}
    print("today", {k: round(q["f1"], 2) for k, q in r.items()}, "mean %.3f found %.2f right %.2f" % tuple(np.nanmean([q[c] for q in r.values()]) for c in ("f1", "found", "right")))
    SETS = {"families": LEVELS[:4], "families+loud": LEVELS[:5], "bands": LEVELS[5:9], "sound": LEVELS[4:], "all": LEVELS}
    res = []
    for (name, names), short, long in itertools.product(SETS.items(), (1.0, 1.5, 2.0, 3.0), (6, 10, 16, 24)):
        D = {k: distance(v[0], names, short, long) for k, v in data.items()}
        q = np.concatenate(list(D.values()))
        for lim, gap in itertools.product(np.quantile(q, (.7, .8, .85, .9, .93, .96)), (6, 10, 16)):
            m = mean_f1(D, items, lim, gap)
            res.append((m[0], m[1], m[2], name, short, long, round(float(lim), 3), gap, np.round(m[3], 2).tolist()))
    res.sort(key=lambda r: -r[0])
    for r in res[:12]: print("%.3f found %.2f right %.2f" % r[:3], *r[3:])
    for s in SETS: print(s, "%.3f" % max(r[0] for r in res if r[3] == s))
    # a rule that knows nothing: one mark every g seconds
    for g in (8, 12, 16, 24): print("every", g, "s: %.3f" % np.nanmean([score(np.arange(g, len(v[0]["loudness"]) / HZ, g), v[1])["f1"] for v in data.values()]))
