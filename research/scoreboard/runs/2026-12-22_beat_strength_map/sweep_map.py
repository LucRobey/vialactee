"""Map of `beat_strength` (work list M22), OPEN tracks only, offline replay of production's rule.

value = clip((m - ref - floor) / (full - floor), 0, 1); only floor, full and the window half width change.
Prints every setting, then leave-one-song-out: the setting is chosen on 9 songs and scored on the tenth.

    PY research/scoreboard/runs/2026-12-22_beat_strength_map/sweep_map.py
"""
import itertools
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-08_beat_strength_decay"))
import tune_decay as t  # noqa: E402

FLOORS = (-20, -17, -15, -14, -13, -12, -11, -10, -9, -8, -6)
FULLS = (-6, -5, -4, -3, -2, -1, 0)
HALVES = (0.06, 0.1)
GRID = [g for g in itertools.product(HALVES, FLOORS, FULLS) if g[2] - g[1] >= 3]


def one(i):
    """All settings on one song: score, share of beats at 0 and at 1."""
    d = t.load()[i]
    out = []
    for half in HALVES:
        r = t.db(t.low_rise(d))
        m = t.win_max(r, half)
        ref = t.heard_pct(m, 95.0, 5.0, forget_s=60.0)
        k = np.clip(np.round(d["bt"] * t.FPS).astype(int), 0, len(m) - 1)
        for h, fl, fu in GRID:
            if h != half:
                continue
            v = t.mapped(m, ref, fl, fu)
            s = t.score([d], lambda _d, vv=v: vv)[0]
            out.append((s, float((v[k] <= 0).mean()), float((v[k] >= 1).mean())))
    return d["id"], out


if __name__ == "__main__":
    n = len(t.load())
    with ProcessPoolExecutor(min(n, 8)) as ex:
        res = list(ex.map(one, range(n)))
    ids = [r[0] for r in res]
    S = np.array([[c for c in r[1]] for r in res], dtype=float)          # song, setting, (score, at0, at1)
    M = S[:, :, 0].mean(0)
    base = GRID.index((0.06, -20, -3))
    for half in HALVES:
        print(f"\nwindow {half * 1000:.0f} ms, mean over songs; rows floor, columns full {FULLS}")
        for fl in FLOORS:
            print(f"{fl:4d} " + " ".join(f"{100 * M[GRID.index((half, fl, fu))]:5.1f}" if (half, fl, fu) in GRID else "    -" for fu in FULLS))
    print("\nbest settings | mean | beats at 0, at 1 | songs", ids)
    for g in [base] + list(np.argsort(-M)[:8]) + [GRID.index((0.06, -12, -3))]:
        print(GRID[g], f"{100 * M[g]:.1f}", f"{100 * S[:, g, 1].mean():.0f}% {100 * S[:, g, 2].mean():.0f}%", np.round(100 * S[:, g, 0]).astype(int))
    for label, keep in (("both windows", range(len(GRID))), ("window 60 ms only", [i for i, g in enumerate(GRID) if g[0] == 0.06])):
        keep = np.array(list(keep))
        got = []
        for i in range(n):
            tr = np.delete(S[:, :, 0], i, 0).mean(0)
            b = keep[np.argmax(tr[keep])]
            got.append(S[i, b, 0])
            print(f"  left out {ids[i]}: chose {GRID[b]}, {100 * S[i, base, 0]:.1f} -> {100 * got[-1]:.1f}")
        print(f"leave-one-out, {label}: {100 * np.mean(got):.1f} against production {100 * M[base]:.1f}")
