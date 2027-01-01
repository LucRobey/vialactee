"""Techno or electro? Set on half of the songs of style_songs.py, scored once on the other half, then tried on the owner's folder.

First question, unchanged: the biggest of the five shares of run_style.py, with techno counted inside electro (electronic = electro + techno).
Second question, only if the answer is electronic, by one of two rules:
    weight   techno when W * share(techno) > share(electro)
    learned  techno when b + sum_i a_i z_i > 0,   z_i = (sqrt(p_i) - mean_i) / spread_i over the 88 electronic styles; a, b by logistic regression, C = 0.01
W, mean, spread, a and b come from the "set" songs only. Writes output/style_songs/scores.json.     PY research/analyzer_trials/style_techno.py"""
import json, re
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from run_style import FAMILIES, OUT, WINDOW_S, classes, family, shares

D = OUT.parent / "style_songs"
FAM = np.array([FAMILIES.index(family(c)) for c in classes()])
ELECTRONIC = (FAM == 2) | (FAM == 3)
W = 4.0


def today(p): return shares(p[None])[0].argmax()


def first(p):
    s = shares(p[None])[0]; s[2] += s[3]; s[3] = 0
    return s.argmax()


def weight(p):
    a, s = first(p), shares(p[None])[0]
    return 3 if a == 2 and W * s[3] > s[2] else a


def learn(P, Y):
    k = (Y == 2) | (Y == 3)
    rule = make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=5000)).fit(np.sqrt(P[k][:, ELECTRONIC]), Y[k] == 3)
    def learned(p):
        a = first(p)
        return 3 if a == 2 and rule.predict(np.sqrt(p[ELECTRONIC])[None])[0] else a
    return learned


def main():
    L = json.loads((D / "list.json").read_text(encoding="utf-8"))
    A = [np.load(D / "answers" / f"{s['style']} {s['track']}.npz")["p"] for s in L]
    P, Y = np.stack([a.mean(0) for a in A]), np.array([FAMILIES.index(s["style"]) for s in L])
    use = np.array([s["use"] == "set" for s in L])
    rules, out = {"today": today, "weight": weight, "learned": learn(P[use], Y[use])}, {}
    for half, k in (("set", use), ("check", ~use)):
        for name, f in rules.items():
            a = np.array([f(p) for p in P[k]])
            T = [np.bincount(a[Y[k] == i], minlength=5).tolist() for i in range(4)]
            out[f"{half} {name}"] = T
            print(f"{half:5s} {name:8s} right {(a == Y[k]).mean():.0%} |", "  ".join(f"{FAMILIES[i]} {T[i][i]}/20" for i in range(4)), "| rows = true style, columns = answer:", T)
    n = round(30 / WINDOW_S)
    for name, f in rules.items():
        r = [np.mean([f(a[s:s + n].mean(0)) == y for s in range(0, max(1, len(a) - n + 1), n)]) for a, y, u in zip(A, Y, use) if not u]
        print("check, 30 s pieces,", name, f"{np.mean(r):.0%}", [f"{np.mean([v for v, y in zip(r, Y[~use]) if y == i]):.0%}" for i in range(4)])
    F = [f for f in sorted(OUT.glob("*.npz")) if not re.match(r"\d\d (?!-)", f.stem) and not f.stem.endswith("_1")]
    Q = [np.load(f)["p"].mean(0) for f in F]
    for name in ("weight", "learned"):
        print("owner's songs moved by", name, [(f.stem[:30], FAMILIES[today(q)], FAMILIES[rules[name](q)]) for f, q in zip(F, Q) if today(q) != rules[name](q)])
    (D / "scores.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
