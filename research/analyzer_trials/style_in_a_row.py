"""A steadier style, and how long it takes to notice a new song, on songs played one after another (style_playlist.py, seeds 1 to 3).

    memory   the last LONG answers (2 min). It starts again (1) after QUIET_S of silence, (2) when its last SHORT answers sound unlike the ones before them:
             1 - sum_i sqrt(a_i b_i) > FAR, a and b being the two means of the 400 values, each divided by its sum
    shown    the two questions of style_techno.py on the mean of the memory; a new style must come twice in a row, and the memory must hold NEED answers (8 s)
LONG, SHORT, FAR and NEED were chosen on the "set" half of the Jamendo songs, in three random orders, never on the owner's songs. The silence limit is a guess.
PY research/analyzer_trials/style_in_a_row.py"""
import json
import numpy as np
from style_steady import FAMILIES, OUT, S, raw, steady
from style_techno import D, learn

LONG, SHORT, FAR, NEED, QUIET, QUIET_S = 60, 3, 0.55, 4, 0.05, 0.3
BOTH = ("Genesis", "Nobody")                                      # the owner: electro and techno, it does not matter


def silences(loud, n):
    g, run = np.zeros(n, bool), 0
    for j, v in enumerate(loud < QUIET):
        run = run + 1 if v else 0
        if run == round(QUIET_S / 0.016): g[min(n - 1, int((j + 1) * 0.016 / S))] = True
    return g


def unlike(a, b): return 1 - float(np.sqrt(a / a.sum()) @ np.sqrt(b / b.sum()))


def shown(P, quiet, rule):
    c, start, now, new, n, out = np.vstack([np.zeros(P.shape[1]), np.cumsum(P, 0, dtype=float)]), 0, -1, None, 0, []
    mean = lambda a, b: (c[b] - c[a]) / (b - a)
    for i in range(1, len(P) + 1):
        if quiet[i - 1]: start = i - 1
        a = max(start, i - LONG)
        if i - SHORT - a >= SHORT and unlike(mean(i - SHORT, i), mean(a, i - SHORT)) > FAR: start = a = i - SHORT
        s = rule(mean(a, i))
        if i >= 5:
            if now < 0 or s == now: now, new, n = s, None, 0
            else:
                n, new = (n + 1 if s == new else 1), s
                if n >= 2 and i - a >= NEED: now, new, n = s, None, 0
        out.append(now)
    return np.array(out)


def main():
    L = [s for s in json.loads((D / "list.json").read_text(encoding="utf-8")) if s["use"] == "set"]
    rule = learn(np.stack([np.load(D / "answers" / f"{s['style']} {s['track']}.npz")["p"].mean(0) for s in L]), np.array([FAMILIES.index(s["style"]) for s in L]))
    Z = [dict(np.load(D / f"playlist_{k}.npz")) for k in (1, 2, 3)]
    want = {str(n): {2, 3} if str(n).startswith(BOTH) else {int(rule(np.load(OUT / f"{n}.npz")["p"].mean(0)))} for n in Z[0]["songs"]}
    for name, f in (("before", lambda z: steady(raw(z["p"], rule))), ("steadier", lambda z: shown(z["p"], silences(z["loud"], len(z["p"])), rule)),
                    ("steadier, no silence heard", lambda z: shown(z["p"], np.zeros(len(z["p"]), bool), rule))):
        late, moves, heard, right, still = [], 0, 0, [], []
        for z in Z:
            o = f(z); t = (np.arange(len(o)) + 1) * S; a, old = 0.0, None
            for n, e in zip(z["songs"], z["ends"]):
                k, w, q = np.flatnonzero((t > a) & (t <= e)), want[str(n)], 0
                ok = np.isin(o[k], list(w))
                if old and not w & old:
                    q = int(ok.argmax()) if ok.any() else len(k); late.append(t[k[q]] - a if ok.any() else np.inf)
                m = int((np.diff(o[k][q:]) != 0).sum()); moves += m; heard += len(k) - q; right.append(ok.mean()); still.append(m == 0); a, old = float(e), w
        p = lambda q: np.percentile(late, q, method="lower")
        print(f"{name:27s} style of the whole song {np.mean(right):.0%} of the time | {moves / (heard * S / 60):.2f} changes a minute, {np.mean(still):.0%} of songs never change | "
              f"a new style is shown after {p(50):.0f} s, 3 in 4 {p(75):.0f} s, 9 in 10 {p(90):.0f} s; within 10 s {np.mean(np.array(late) <= 10):.0%} (n = {len(late)})")


if __name__ == "__main__":
    main()
