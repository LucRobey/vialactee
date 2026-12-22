"""How long should the bar count remember? OPEN tracks, exact beat-level replay (beatlab.py).

leak    the score S of each position is a plain fading sum: S = (1 - 1/tau) * S(moved on by one) + e; no jump chance.
slow    production's tracker, plus LAM times a fading MEAN of the evidence (time constant tau beats) that moves on with
        the count and is not limited by the jump chance: the song's habit.
"""
import itertools
from beatlab import *


def run(s, w=(.3, 1., .5, .4, .2), leak=None, slow=None, ahead=True, w_ahead=.5, eps=.01, clip=3.0, hold=0.0):
    """leak: tau; slow: (tau, lam). Position after each beat."""
    c = clip
    def ev2(z):
        back = w[1] * z[1] + w[2] * z[2]; chg = w[3] * z[3] + (0. if z[4] != z[4] else w[4] * z[4]); low = w[0] * z[0]
        return [max(-c, min(c, v)) for v in (-back + chg + low, back, -back - chg, back)]
    def move(S, step):
        n = len(S); m = max(S); ex = [math.exp(v - m) for v in S]; tot = sum(ex) * eps / (n - 1)
        o = [math.log((1 - eps) * ex[(p - step) % n] + tot) for p in range(n)]; m = max(o)
        return [v - m for v in o]
    cap = bps.CAP_S
    S = {4: [0.] * 4, 8: [0.] * 8}; L = {4: [0.] * 4, 8: [0.] * 8}; out = []
    for i in range(len(s["k"])):
        st, z = s["step"][i], s["z"][i]
        for n in (4, 8):
            if st < 0:
                S[n] = [0.] * n; L[n] = [0.] * n
            elif leak:
                S[n] = [S[n][(p - st) % n] * (1 - 1 / leak) for p in range(n)]
            else:
                S[n] = move(S[n], st)
            if slow: L[n] = [L[n][(p - st) % n] * (1 - 1 / slow[0]) for p in range(n)] if st >= 0 else L[n]
        if z is not None:
            e = ev2(z)
            for n in (4, 8):
                for p in range(4):
                    q = p if n == 4 else 2 * p
                    S[n][q] += e[p]
                    if slow: L[n][q] += e[p] / slow[0]
                if not leak:
                    m = max(S[n]) - cap; S[n] = [max(m, v) for v in S[n]]
        half = s["half"][i]; n = 8 if half else 4
        T = list(S[n])
        if slow:
            f = slow[1] * (2 if half else 1)
            T = [a + f * b for a, b in zip(T, L[n])]
        if ahead:
            for k, za in enumerate(s["ahead"][i], 1):
                e = ev2(za)
                for p in range(n):
                    q = (p + k) % n
                    if not half: T[p] += w_ahead * e[q]
                    elif q % 2 == 0: T[p] += w_ahead * e[q // 2]
        a = max(range(n), key=T.__getitem__)
        out.append(a // 2 + 1 if half else a + 1)
    return np.array(out)


def job(kw):
    return [score(s, run(s, **kw)) for s in DATA]


def init():
    global DATA
    DATA = load_all()


def table(cfgs, top=None):
    with Pool(12, init) as p:
        R = np.array(p.map(job, [c for c in cfgs]))
        N = np.array(p.map(job, [dict(c, ahead=False) for c in cfgs]))
    order = np.arange(len(cfgs)) if top is None else np.argsort(-R.mean(1))[:top]
    for i in order:
        print(f"{R[i].mean():5.1f} | no ahead {N[i].mean():5.1f} | {str(cfgs[i]):70s} | " + " ".join(f"{t}:{v:.0f}" for t, v in zip(OPEN, R[i])))
    return R, N


if __name__ == "__main__":
    table([{}] + [dict(leak=t) for t in (8, 16, 24, 32, 48, 64, 96, 128, 256)]
          + [dict(eps=e) for e in (.003, .001, .0001, .00001)]
          + [dict(slow=(t, l)) for t in (32, 64, 128) for l in (4, 8, 16, 32, 64)])
