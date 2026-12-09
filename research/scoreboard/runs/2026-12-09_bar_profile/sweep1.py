"""Chroma change added to production's rule, and how long the tracker remembers. OPEN tracks."""
from fast import *
S = songs()
def rule(mid=1, high=.5, chg=.4, low=.3, ch=0., ch3=None, g=1., names=("chroma1",)):
    def f(Z):
        B = mid * Z[:, IX["mid"]] + high * Z[:, IX["high"]]; C = chg * Z[:, IX["chg"]]; L = low * Z[:, IX["low"]]
        H = ch * sum(Z[:, IX[n]] for n in names)
        return g * np.stack([-B + C + L + H, B, -B - C - H, B], 1)
    return lambda s: f
show("production", S, rule())
for ch in (.2, .4, .6, .8): show(f"chroma1 {ch}", S, rule(ch=ch))
for ch in (.2, .4): show(f"chroma1+2 {ch}", S, rule(ch=ch, names=("chroma1", "chroma2")))
for ch in (.4, .8): show(f"chroma2 {ch}", S, rule(ch=ch, names=("chroma2",)))
for g in (.25, .5):
  for eps in (.0003, .001, .003, .01):
    for wa in (.5, 1.):
      show(f"prod+chroma.4 g{g} eps{eps} ahead{wa}", S, rule(ch=.4, g=g), dict(eps=eps, w_ahead=wa, cap=30))
for eps in (.0001, .001, .003, .03):
    show(f"prod+chroma.4 g1 eps{eps}", S, rule(ch=.4), dict(eps=eps, cap=30))
# where the errors are
for s in S:
    pos = track(s, production); e = (pos[s.gi[s.ok]] - s.bp[s.ok]) % 4; t = s.d["bt"][s.ok]
    runs = []; a = 0
    for i in range(1, len(e) + 1):
        if i == len(e) or e[i] != e[a]:
            if e[a] and i - a >= 8: runs.append(f"{t[a]:.0f}-{t[i-1]:.0f}s:{[0,'+1','2','-1'][e[a]]}")
            a = i
    print(s.id, " ".join(runs))
