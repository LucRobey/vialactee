"""The song's own bar profile, learned live: for each position p the running mean mu[p] of the beat's features (z), over
about TAU bars, weighted by how likely the count thinks p is; a beat is then also compared with the four means. OPEN."""
import itertools
import numpy as np
from multiprocessing import Pool
from fast import *
from sweep2 import rule
SUB = {"beat": ["low", "mid", "high", "chg", "chroma1"],
       "prof4": [f"{g}{i}" for g in GROUPS for i in (0, 4, 8, 12)] + ["chg", "chroma1"],
       "prof16": [f"{g}{i}" for g in GROUPS for i in range(N)]}
def track2(s, ev, P, names, w, tau):
    P = dict(P0, **P); eps = P["eps"]; ix = [IX[n] for n in names]; D = len(ix)
    C = P["clip"]; e0 = np.clip(ev(s.Z), -C, C); X = np.clip(s.Z[:, ix], -3, 3)
    mu = np.zeros((4, D)); S = {4: np.zeros(4), 8: np.zeros(8)}; pos = np.zeros(len(s.k), int)
    def ad(x): m = mu - mu.mean(0); return np.clip(w * (x @ m.T - .5 * (m * m).sum(1)) / np.sqrt(D), -C, C)
    for j in range(len(s.k)):
        e = np.clip(e0[j] + ad(X[j][None])[0], -C, C)
        for n in (4, 8):
            x = S[n]
            if s.step[j] < 0: x = np.zeros(n)
            elif j > 0:
                x = np.logaddexp(np.roll(x, s.step[j]) + np.log(1 - eps), np.log(eps / (n - 1)) + np.logaddexp.reduce(x)); x = x - x.max()
            x = x.copy()
            if n == 4: x += e
            else: x[::2] += e
            S[n] = np.maximum(x, x.max() - P["cap"])
        n = 8 if s.half[j] else 4
        if len(s.A[j]):
            Xa = np.clip(s.A[j][:, ix], -3, 3); ae = np.clip(np.clip(ev(s.A[j]), -C, C) + ad(Xa), -C, C)
        else: ae = np.zeros((0, 4))
        tot = S[n] + P["w_ahead"] * roll_ahead(ae, n)
        st = int(np.argmax(tot)); pos[j] = st // 2 + 1 if n == 8 else st + 1
        q = np.exp(tot - np.logaddexp.reduce(tot))
        if n == 8: q = q[::2]
        mu += (q[:, None] / tau) * (X[j] - mu)
    return pos
R0 = {"prod": ((.4, 0, 0, .3, 1.), {}), "chroma": ((.4, 0, .2, .5, 1.), {})}
GRID = list(itertools.product(R0, SUB, (0, .5, 1, 2, 4), (16, 64)))
def one(t):
    s = Song(t)
    return [100 * score(s, track2(s, rule(*R0[r][0]), R0[r][1], SUB[f], w, tau)) for r, f, w, tau in GRID]
if __name__ == "__main__":
    with Pool(10) as p: R = np.array(p.map(one, OPEN))
    for g, v in zip(GRID, R.T): print(f"{str(g):34s} {v.mean():.1f} |", " ".join(f"{t}:{x:.0f}" for t, x in zip(OPEN, v)))
