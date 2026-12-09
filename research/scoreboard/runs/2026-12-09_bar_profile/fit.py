"""Measured weights: a ridge multinomial logistic fit of the bar position from the z features of our own beats, each
song scored with weights learned on the nine others (leave one song out)."""
import sys
import numpy as np
from scipy.optimize import minimize
from fast import *
S = songs()
SETS = {"prod4": ["low", "mid", "high", "chg"], "prod4+chroma": ["low", "mid", "high", "chg", "chroma1"],
 "groups": ["kick7", "snare7", "hat7", "chg", "chroma1"],
 "groups+": ["kick7", "snare7", "hat7", "chg", "chroma1", "chroma2", "shape2", "lowshape1", "low", "mid", "high"],
 "M28 profiles": [n for n in NAMES if n[:-1].rstrip("0123456789") in GROUPS or n[:-2] in GROUPS] }
SETS["M28 profiles"] = [f"{g}{i}" for g in GROUPS for i in range(N)]
SETS["M28 profiles+chg+chroma"] = SETS["M28 profiles"] + ["chg", "chroma1"]
SETS["all"] = NAMES
def fit(S, names, lam):
    ix = [IX[n] for n in names]
    X, Y, W = [], [], []
    for s in S:
        m = s.y > 0
        X.append(s.Z[m][:, ix]); Y.append(s.y[m] - 1); W.append(np.full(m.sum(), 1 / m.sum()))
    X = np.clip(np.vstack(X), -3, 3); Y = np.concatenate(Y); W = np.concatenate(W) / len(S)
    T = np.eye(4)[Y]; k = len(ix)
    def f(w):
        w = w.reshape(4, k); L = X @ w.T; lp = L - np.logaddexp.reduce(L, 1)[:, None]
        g = ((np.exp(lp) - T) * W[:, None]).T @ X + lam * w
        return -np.sum(W[:, None] * T * lp) + .5 * lam * np.sum(w * w), g.ravel()
    w = minimize(f, np.zeros(4 * k), jac=True, method="L-BFGS-B").x.reshape(4, k)
    return ix, w
def ev(ix, w, c): return lambda Z: c * np.clip(Z[:, ix], -3, 3) @ w.T
if __name__ == "__main__":
    show("production", S, lambda s: production)
    for nm, names in SETS.items():
        for lam in (0.01, 0.1):
            fits = {s.id: fit([x for x in S if x is not s], names, lam) for s in S}
            for c in (1, 2, 4):
                show(f"{nm} lam {lam} x{c}", S, {s.id: ev(*fits[s.id], c) for s in S})
