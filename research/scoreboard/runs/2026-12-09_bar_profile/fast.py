"""Fast replay of the bar counter on the recorded beats, with any set of features and weights. OPEN tracks only.
Features of a beat at arrival index a with interval h: production's low/mid/high/chg, the 16-point profile of kick,
snare and hat over the beat after a, the chroma change, over 1 and 2 beats. All z-scored causally over about 64 beats."""
import numpy as np
from scipy.ndimage import maximum_filter1d
from lab import *
from profile import GROUPS

N = 16
db = lambda x: 10 * np.log10(np.maximum(x, 0) + 1e-6)

def prep(d):
    r = d["rise"]
    p = {"low": maximum_filter1d(db(r[:, 0:4].sum(1)), 7), "mid": maximum_filter1d(db(r[:, 8:20].sum(1)), 7),
         "high": maximum_filter1d(db(r[:, 20:32].sum(1)), 7)}
    for g, bs in GROUPS.items():
        p[g] = maximum_filter1d(db(r[:, bs].sum(1)), 3)
        p[g + "7"] = maximum_filter1d(db(r[:, bs].sum(1)), 7)
    ch = d["chroma"] / (np.linalg.norm(d["chroma"], axis=1, keepdims=True) + 1e-9)
    lev = np.log(d["level"] + 1e-4)
    p["c_shape"] = np.vstack([np.zeros(22), np.cumsum(lev[:, 4:26], 0)])
    p["c_low"] = np.vstack([np.zeros(6), np.cumsum(lev[:, :6], 0)])
    p["c_chroma"] = np.vstack([np.zeros(12), np.cumsum(ch, 0)])
    return p

NAMES = ["low", "mid", "high", "chg", "chroma1", "chroma2", "shape2", "lowshape1", "kick7", "snare7", "hat7"] \
        + [f"{g}{i}" for g in GROUPS for i in range(N)]

def feats(p, a, h):
    """a, h arrays -> (len, len(NAMES))."""
    n = len(p["low"]); a = np.asarray(a, int); hi = np.asarray(h, int)
    c = lambda x: np.clip(x, 0, n - 1)
    out = [p[k][c(a)] for k in ("low", "mid", "high")]
    def chg(key, nb, dm, off=0):
        C = p[key]; f = lambda i: C[np.clip(i, 0, n)]
        w = nb * hi
        v = ((f(a + off + w) - f(a + off)) - (f(a + off) - f(a + off - w))) / w[:, None]
        if dm: v = v - v.mean(1, keepdims=True)
        return np.linalg.norm(v, axis=1)
    out += [chg("c_shape", 1, True), chg("c_chroma", 1, False), chg("c_chroma", 2, False), chg("c_shape", 2, True), chg("c_low", 1, True)]
    out += [p[g + "7"][c(a)] for g in GROUPS]
    for g in GROUPS:
        for i in range(N):
            out.append(p[g][c(np.round(a + i / N * h).astype(int))])
    return np.array(out).T

class Song:
    def __init__(s, t):
        s.id = t; s.d = d = load(t)
        s.rows = np.load(REC / f"beats_{t}.npy")
        s.k, s.a, s.ibi, s.step, s.half = s.rows[:, 0].astype(int), s.rows[:, 1].astype(int), s.rows[:, 2], s.rows[:, 3].astype(int), s.rows[:, 4] > 0
        p = prep(d); nb = len(s.k)
        s.F = feats(p, s.a, s.ibi.astype(int))
        # causal z: running mean, spread after pushing beat j
        m = np.zeros(s.F.shape[1]); v = np.ones_like(m); s.M = np.zeros_like(s.F); s.V = np.ones_like(s.F)
        for j in range(nb):
            al = max(1 / 64, 1 / (j + 1)); dd = s.F[j] - m; m = m + al * dd; v = (1 - al) * (v + al * dd * dd); s.M[j], s.V[j] = m, v
        s.Z = (s.F - s.M) / (np.sqrt(s.V) + 1e-6); s.Z[:3] = 0
        s.K = ((300 - 2 * s.ibi) // s.ibi).astype(int)
        s.A = []                            # look-ahead features, z with the statistics at j
        for j in range(nb):
            k = np.arange(1, s.K[j] + 1)
            f = feats(p, np.round(s.a[j] + k * s.ibi[j]), np.full(len(k), int(s.ibi[j])))
            s.A.append((f - s.M[j]) / (np.sqrt(s.V[j]) + 1e-6) * (j >= 3))
        i = np.clip(np.round(d["bt"] * 60).astype(int), 0, d["n"] - 1) + LEAD
        s.gi = np.searchsorted(s.k, i, side="right") - 1          # beat shown at each truth beat
        s.ok = d["ok"] & (s.gi >= 0); s.nk = d["ok"].sum(); s.bp = d["bp"]
        # label of each of our beats: the truth position of the beat within 4 ticks
        s.y = np.zeros(nb, int)
        tk = d["bt"] * 60
        for j in range(nb):
            q = np.argmin(abs(tk - s.a[j]))
            if abs(tk[q] - s.a[j]) < 5 and d["ok"][q]: s.y[j] = d["bp"][q]
        s.name = t

P0 = dict(eps=0.01, w_ahead=0.5, cap=12.0, clip=3.0)

def roll_ahead(A_e, n):
    out = np.zeros(n)
    for k in range(len(A_e)):
        q = (np.arange(n) + k + 1) % n
        if n == 4: out += A_e[k][q]
        else: out += np.where(q % 2 == 0, A_e[k][q // 2], 0)
    return out

def track(s, ev, P=P0):
    """ev(Z rows) -> evidence rows of 4. Returns the position at each beat."""
    P = dict(P0, **P); eps = P["eps"]
    e = np.clip(ev(s.Z), -P["clip"], P["clip"])
    S = {4: np.zeros(4), 8: np.zeros(8)}; pos = np.zeros(len(s.k), int)
    for j in range(len(s.k)):
        for n in (4, 8):
            x = S[n]
            if s.step[j] < 0: x = np.zeros(n)
            elif j > 0:
                x = np.logaddexp(np.roll(x, s.step[j]) + np.log(1 - eps), np.log(eps / (n - 1)) + np.logaddexp.reduce(x))
                x = x - x.max()
            x = x.copy()
            if n == 4: x += e[j]
            else: x[::2] += e[j]
            S[n] = np.maximum(x, x.max() - P["cap"])
        n = 8 if s.half[j] else 4
        ae = np.clip(ev(s.A[j]), -P["clip"], P["clip"]) if len(s.A[j]) else np.zeros((0, 4))
        st = int(np.argmax(S[n] + P["w_ahead"] * roll_ahead(ae, n)))
        pos[j] = st // 2 + 1 if n == 8 else st + 1
    return pos

def score(s, pos):
    return np.sum(pos[s.gi[s.ok]] == s.bp[s.ok]) / s.nk

IX = {k: i for i, k in enumerate(NAMES)}
def production(Z):
    B = Z[:, IX["mid"]] + .5 * Z[:, IX["high"]]; C = .4 * Z[:, IX["chg"]]; L = .3 * Z[:, IX["low"]]
    return np.stack([-B + C + L, B, -B - C, B], 1)

def songs():
    import pickle
    f = REC / "songs.pkl"
    if f.exists(): return pickle.loads(f.read_bytes())
    S = [Song(t) for t in OPEN]; f.write_bytes(pickle.dumps(S)); return S

def show(label, S, ev_of, P={}):
    v = [100 * score(s, track(s, ev_of(s) if not isinstance(ev_of, dict) else ev_of[s.id], P)) for s in S]
    print(f"{label:46s} {np.mean(v):5.1f} | " + " ".join(f"{s.id}:{x:.0f}" for s, x in zip(S, v)), flush=True)
    return np.mean(v)

if __name__ == "__main__":
    S = songs(); show("production rule", S, lambda s: production)
