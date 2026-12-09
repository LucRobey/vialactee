"""One moment of an open song, worked through with the candidate's own numbers: python moment.py <song> <t0> <n beats>.
Song time of a tick k is (k - 300) / 60 s."""
import sys
import numpy as np
from lab import *
import research.experiments.models.ChordBarAudioAnalyzer as M
t, t0, nb = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
d = load(t); log = []
class Rep(M.ChordBarSignal):
    def update(s, *a): s.chroma = d["chroma"][s.k]; super().update(*a)
    def _evidence(s):
        super()._evidence()
        if s._calls == 1:
            f, z = s._feat, s._z
            s.row = [z[1].z(f[1]), z[2].z(f[2]), z[0].z(f[0]), z[3].z(f[3]), s._nval, s._nz.m, s._nz.v ** .5, s._nz.z(s._nval), s._e.copy()]
    def _beat(s, now, ahead):
        s.row = None; super()._beat(now, ahead); log.append((s.k + ahead * 60, s.row, s._S.copy(), s._look.copy(), s._pos))
pos, _ = replay(d, Rep)
prod = d["pos"]
i = np.clip(np.round(d["bt"] * 60).astype(int), 0, d["n"] - 1) + LEAD
fix = d["ok"] & (pos[i] == d["bp"]) & (prod[i] != d["bp"]); lost = d["ok"] & (pos[i] != d["bp"]) & (prod[i] == d["bp"])
print(f"fixed beats {fix.sum()} (between {d['bt'][fix].min():.0f} and {d['bt'][fix].max():.0f} s), newly wrong {lost.sum()}")
print("fixed at (s):", " ".join(f"{x:.0f}" for x in d["bt"][fix][::6]))
for tk, r, S, L, p in log:
    ts = (tk - 300) / 60
    if ts < t0 or nb <= 0 or r is None: continue
    nb -= 1; q = np.argmin(abs(d["bt"] - ts)); g = int(round(d["bt"][q] * 60)) + LEAD
    print(f"{ts:6.2f}s truth {d['bp'][q]} prod {prod[g]:.0f} cand {p} | zmid {r[0]:+.2f} zhigh {r[1]:+.2f} zlow {r[2]:+.2f} zchg {r[3]:+.2f} NOTES {r[4]:.3f} mean {r[5]:.3f} spread {r[6]:.3f} znotes {r[7]:+.2f} | e {np.round(r[8],2)} | S {np.round(S,2)} | total {np.round(L,2)}")
