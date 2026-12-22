"""One beat of Message In A Bottle where production loses the count and the habit keeps it: S, habit, look-ahead."""
from beatlab import *
s = [x for x in load_all() if x["id"] == "05"][0]
prod = count(s); g = s["g"]
def trace(stop, tau=64., lam=8.):
    S, H = np.zeros(4), np.zeros(4)
    for i in range(stop + 1):
        st = s["step"][i]
        if st >= 0:
            tot = np.logaddexp.reduce(S); S = np.logaddexp(np.roll(S, st) + math.log(.99), math.log(.01 / 3) + tot); S -= S.max()
            H = np.roll(H, st) * (1 - 1 / tau)
        e = np.zeros(4)
        if s["z"][i] is not None:
            e = ev(s["z"][i]); S = S + e; S = np.maximum(S, S.max() - 12.); H = H + e / tau
    A = np.zeros(4)
    for k, z in enumerate(s["ahead"][stop], 1):
        A += .5 * np.roll(ev(z), -k)
    return S, H, A, e
import memory
new = memory.run(s, slow=(64, 8)); n = 0
for j in np.flatnonzero(s["ok"] & (s["bt"] > 60)):
    i = g[j]
    if prod[i] != s["bp"][j] and new[i] == s["bp"][j] and not s["half"][i] and s["z"][i] is not None:
        S, H, A, e = trace(i); f = lambda v: np.round(v, 2).tolist()
        print(f"{s['bt'][j]:.2f} s truth {s['bp'][j]} production {prod[i]} candidate {new[i]} | S {f(S)} | H {f(H)} | ahead {f(A)} | S+ahead {f(S + A)} | with 8H {f(S + A + 8 * H)}")
        n += 1
        if n >= 6: break
