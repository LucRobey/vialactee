"""Offline replay, OPEN tracks only, of the rule that picks which half of the doubled beats is played.

Reads record.py's output (one row per beat of the fast chain). The replay of production's rule must give exactly the
beats production played (asserted). Variants: the running mean's length tau (beats of each half), a margin delta the
other half must win by before we switch (log10 units: 0.1 = 26% louder), other bands, and no switch at all.

    PY research/scoreboard/runs/2026-12-09_beat_misses/tune.py
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(HERE.parent / "2026-12-09_beat_confidence"))
import measure as m  # noqa: E402

REC = REPO / "research" / "scoreboard" / "output" / "beat_misses"


def replay(z, tau=16.0, delta=0.0, feat=lambda z: z["high"], slip=False):
    """(played flags, number of switches while halving). slip: keep the half by time: an interval under 0.75 or over
    1.5 periods shifts the count so that a lost or added chain beat does not change halves."""
    f = feat(z); M = [0.0, 0.0]; n = [0, 0]; cur = None; switches = 0
    played = np.ones(len(f), bool); j = 1
    for i in range(len(f)):
        step = 1
        if slip and i > 0:
            step = int(np.floor((z["b"][i] - z["b"][i - 1]) / z["T"][i] + 0.5))
        j = (j + step) % 2
        n[j] += 1
        M[j] = f[i] if n[j] == 1 else M[j] + (f[i] - M[j]) / tau
        if min(n) == 0:
            continue
        on = z["H"][i] > 0.5 and 3600.0 / max(z["T"][i], 1e-6) >= 140.0
        if cur is None or (M[1 - cur] - M[cur] > delta) or (delta == 0 and cur == 1 and M[0] >= M[1]):
            new = (0 if M[0] >= M[1] else 1) if cur is None else 1 - cur
            switches += int(on and cur is not None)
            cur = new
        if on:
            played[i] = j == cur
    return played, switches


def main():
    D = m.load()
    Z = {d["id"]: dict(np.load(REC / f"{d['id']}.npz")) for d in D}
    for d in D:
        p, _ = replay(Z[d["id"]])
        assert np.array_equal(p, Z[d["id"]]["played"]), d["id"]
    print("replay of production's rule = production's beats on all 10 open songs")

    def show(label, **kw):
        rs, sw = [], []
        for d in D:
            z = Z[d["id"]]
            p, s = replay(z, **kw)
            rs.append(m.score(d, z["b"][p] / 60.0)); sw.append(s)
        pick = [i for i, d in enumerate(D) if d["id"] in ("03", "07", "11", "19")]
        print(f"{label:34s} F1 {100 * np.mean([r['f1'] for r in rs]):5.2f} found {100 * np.mean([r['found'] for r in rs]):5.1f} "
              f"right {100 * np.mean([r['right'] for r in rs]):5.1f} | "
              + " ".join(f"{D[i]['id']}:{100 * rs[i]['f1']:5.1f} (sw {sw[i]})" for i in pick))

    show("production (tau 16, no margin)")
    for t in (4, 8, 32, 64):
        show(f"tau {t}", tau=float(t))
    for t in (8, 16, 32):
        for dl in (0.05, 0.1, 0.15, 0.2, 0.3, 0.5):
            show(f"tau {t}, margin {dl}", tau=float(t), delta=dl)
    show("no switch ever", delta=99.0)
    for dl in (0.1, 0.2, 0.3):
        show(f"tau 16, margin {dl}, count by time", delta=dl, slip=True)
    for name in ("low", "snare", "all"):
        for dl in (0.0, 0.1, 0.2):
            show(f"bands {name}, margin {dl}", feat=lambda z, k=name: z[k], delta=dl)
    for dl in (0.0, 0.1, 0.2):
        show(f"high + low, margin {dl}", feat=lambda z: z["high"] + z["low"], delta=dl)


main()
