"""Exact beat-level replay of production's bar counter, OPEN tracks only.

The unusualness (z) of each clue does not depend on the weights, so it is recorded once per beat, for the beat counted
and for the beats looked at ahead (`record`, through production's own code on the recordings of run
2026-12-09_bar_profile). Any weighting or counting rule can then be replayed in milliseconds.

    PY research/scoreboard/runs/2026-12-22_bar_downbeat_memory/beatlab.py        records, and checks the replay
"""
import math
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-09_bar_profile"))
import lab  # noqa: E402
from lab import LEAD, OPEN, bps  # noqa: E402

FILE = lab.REPO / "research/scoreboard/output/bar_memory.pkl"
CLUES = ("low", "mid", "high", "chg", "notes")


def record(t):
    d = lab.load(t)
    beats = []

    class Rec(bps.BarPositionSignal):
        def update(self, now, dt, rises, levels, is_beat, phase, bpm, signals):
            super().update(now, dt, rises, levels, is_beat, phase, bpm, signals, d["chroma"][self.k])

        def _evidence(self):
            super()._evidence()
            z, f = self._z, self._feat
            self.zs.append([z[i].z(f[i]) for i in range(4)] + [self._nz.z(self._notes) if self._notes >= 0 else np.nan])

        def _move(self, S, tmp, step):
            self.step = step
            bps.BarPositionSignal._move(S, tmp, step)

        def _beat(self, now, ahead):
            self.zs, self.step, last = [], None, self._last
            self.kb = self.k
            self.first_ok = None
            orig = self._features
            calls = []

            def ft(a, h):
                r = orig(a, h); calls.append(r); return r
            self._features = ft
            super()._beat(now, ahead)
            del self._features
            step = -1 if self.step is None else self.step       # -1: a new count
            Z = self.zs
            here = Z.pop(0) if calls and calls[0] else None
            beats.append((self.k, step, self.half, here, np.array(Z).reshape(-1, 5), (self.k - LEAD) / 60.0 + ahead))

    pos, _ = lab.replay(d, Rec)
    i = np.clip(np.round(d["bt"] * 60).astype(int), 0, d["n"] - 1) + LEAD
    ks = np.array([b[0] for b in beats])
    g = np.searchsorted(ks, i, side="right") - 1
    return dict(id=t, k=ks, step=[b[1] for b in beats], half=[b[2] for b in beats], z=[b[3] for b in beats],
                ahead=[b[4] for b in beats], t=np.array([b[5] for b in beats]), g=g, bt=d["bt"], bp=d["bp"],
                ok=d["ok"] & np.isfinite(pos[i]), exact=lab.grade(d, pos), prod=[int(pos[k]) for k in ks])


def ev(z, w=(.3, 1., .5, .4, .2)):
    """Evidence for positions 1..4 from the five z of a beat (production's rule)."""
    back = w[1] * z[1] + w[2] * z[2]
    chg = w[3] * z[3] + (0.0 if z[4] != z[4] else w[4] * z[4])
    low = w[0] * z[0]
    c = bps.CLIP
    return np.array([max(-c, min(c, v)) for v in (-back + chg + low, back, -back - chg, back)])


def count(s, evid=None, ahead=True, eps=bps.EPS, w_ahead=bps.W_AHEAD):
    """Position after each beat. evid(i, z, beats_ahead) -> 4 values; default production's."""
    evid = evid or (lambda i, z, k: ev(z))
    S, S8, out = np.zeros(4), np.zeros(8), []

    def move(S, step):
        n = len(S); tot = np.logaddexp.reduce(S)
        S = np.logaddexp(np.roll(S, step) + math.log(1 - eps), math.log(eps / (n - 1)) + tot)
        return S - S.max()
    for i in range(len(s["k"])):
        st = s["step"][i]
        if st < 0:
            S, S8 = np.zeros(4), np.zeros(8)
        else:
            S, S8 = move(S, st), move(S8, st)
        if s["z"][i] is not None:
            e = evid(i, s["z"][i], 0)
            S = S + e; S = np.maximum(S, S.max() - bps.CAP_S)
            S8 = S8.copy(); S8[::2] += e; S8 = np.maximum(S8, S8.max() - bps.CAP_S)
        half = s["half"][i]
        T = (S8 if half else S).copy(); n = len(T)
        if ahead:
            for k, z in enumerate(s["ahead"][i], 1):
                e = evid(i, z, k)
                for p in range(n):
                    q = (p + k) % n
                    if not half: T[p] += w_ahead * e[q]
                    elif q % 2 == 0: T[p] += w_ahead * e[q // 2]
        a = int(np.argmax(T))
        out.append(a // 2 + 1 if half else a + 1)
    return np.array(out)


def score(s, pos):
    g = s["g"]; p = np.where(g >= 0, pos[np.maximum(g, 0)], 0)
    return 100 * float(np.mean(p[s["ok"]] == s["bp"][s["ok"]]))


def load_all():
    return pickle.loads(FILE.read_bytes())


if __name__ == "__main__":
    with Pool(10) as p:
        S = p.map(record, OPEN)
    FILE.write_bytes(pickle.dumps(S))
    for s in S:
        c = count(s)
        print(s["id"], f"exact {100 * s['exact']:.1f} replay {score(s, c):.1f} same {np.mean(c == s['prod']):.4f} beats {len(c)} half {np.mean(s['half']):.2f}"
              f" steps {[int(np.sum(np.array(s['step']) == v)) for v in (-1, 0, 1, 2)]} no look-ahead {score(s, count(s, ahead=False)):.1f}")
    print("mean", np.mean([score(s, count(s)) for s in S]), np.mean([score(s, count(s, ahead=False)) for s in S]))
