"""The answer of the style network made steady, second by second: how long to remember, how long a new style must lead.

    m(k)  = mean of the 400 values of the last WINDOW answers (one every 2.05 s, the first after FIRST of them)
    a(k)  = the style by the two questions of style_techno.py on m(k)
    shown = a(k) once it has been the same for HOLD answers in a row, else unchanged
WINDOW and HOLD were chosen on the "set" half: 10 to 45 s and 2 to 10 s all give 61 to 64% right there; 20 s and 6 s change about once in two minutes and
follow a new song in about 14 s. The table of the check half uses the live ear (live_style.py), one tick at a time.
PY research/analyzer_trials/style_steady.py      (after style_songs.py, run_style.py, live_style.py)"""
import json, re
import numpy as np
from style_techno import D, FAMILIES, OUT, WINDOW_S as S, learn

WINDOW, HOLD, FIRST = 10, 3, 5


def raw(P, rule, n=WINDOW):
    return [rule(P[max(0, k + 1 - n):k + 1].mean(0)) if k + 1 >= FIRST else -1 for k in range(len(P))]


def steady(r, h=HOLD):
    out, now, new, c = [], -1, None, 0
    for a in r:
        if a < 0:
            out.append(-1); continue
        if now < 0 or a == now:
            now, new, c = a, None, 0
        else:
            c, new = (c + 1 if a == new else 1), a
            if c >= h:
                now, new, c = a, None, 0
        out.append(now)
    return np.array(out)


def main():
    L = json.loads((D / "list.json").read_text(encoding="utf-8")); Y = np.array([FAMILIES.index(s["style"]) for s in L]); use = np.array([s["use"] == "set" for s in L])
    lab, live = ([np.load(D / d / f"{s['style']} {s['track']}.npz")["p"] for s in L] for d in ("answers", "live"))
    rule = learn(np.stack([a.mean(0) for a in lab])[use], Y[use])
    O = [(o := steady(raw(p, rule)))[o >= 0] for p in live]; moves = lambda X: np.mean([(np.diff(o) != 0).sum() / (len(o) * S / 60) for o in X])
    C = [i for i in range(len(L)) if not use[i]]
    T = np.array([np.mean([np.bincount(O[i], minlength=5) / len(O[i]) for i in C if Y[i] == y], 0) for y in range(4)])
    print("check half, live, share of the time; rows = true style, columns =", FAMILIES); print((100 * T).round().astype(int))
    print("right %.0f%%, electro or techno counted as one %.0f%%, changes a minute %.2f, songs that never change %d of %d" % (100 * np.mean(np.diag(T)), 100 * np.mean([T[0, 0], T[1, 1], T[2, 2:4].sum(), T[3, 2:4].sum()]), moves([O[i] for i in C]), sum(len(set(O[i])) == 1 for i in C), len(C)))
    rng, good, d = np.random.default_rng(0), [i for i in C if O[i][-20:].tolist().count(Y[i]) == 20 and rule(live[i].mean(0)) == Y[i]], []
    for i, j in rng.choice(good, (600, 2)):
        if Y[i] != Y[j] and len(d) < 150:
            o = steady(raw(np.concatenate([live[i][-40:], live[j][:60]]), rule))[len(live[i][-40:]):]; w = np.flatnonzero(o == Y[j]); d.append((w[0] + 1) * S if len(w) else 999.0)
    print("a new song of another style: shown after %.0f s (median), %.0f s (9 in 10)" % (np.median(d), np.percentile(d, 90)))
    F = [f for f in sorted(OUT.glob("*.npz")) if not re.match(r"\d\d (?!-)", f.stem) and not f.stem.endswith("_1")]; Q = [np.load(f)["p"] for f in F]; Oq = [(o := steady(raw(q, rule)))[o >= 0] for q in Q]
    print("owner's 69 songs: %.0f%% of the time the group of the whole song, changes a minute %.2f" % (100 * np.mean([(o == rule(q.mean(0))).mean() for o, q in zip(Oq, Q)]), moves(Oq)))
    for f, o in zip(F, Oq):
        if re.match("Genesis|Nobody|01-Pl|Sultans|Pumped|Stayin|Another One", f.stem): print("  ", f.stem[:28], {FAMILIES[k]: f"{v / len(o):.0%}" for k, v in enumerate(np.bincount(o, minlength=5)) if v})


if __name__ == "__main__":
    main()
