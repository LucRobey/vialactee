"""Ways not to read a hit on 1 or 3 as a snare (work list M31). OPEN tracks, exact beat-level replay of production's
counter with its habit (tools and records of run 2026-12-22_bar_downbeat_memory; its beatlab.py must not be re-run).

B is the snare evidence (for 2 and 4, against 1 and 3); production: B = z_mid + 0.5 z_high.
    minus  B - g * z_low                 a low hit speaks for 1 and 3
    gate   B * (1 - g) when z_low > c and B > 0     a snare that comes with a low hit counts less
    excess (z_mid - g * max(0, z_low)) + 0.5 (z_high - g * max(0, z_low))
    onlymid / high weight: B = z_mid + h z_high
    squash limit * tanh(B / limit)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "2026-12-22_bar_downbeat_memory"))
import memory
from beatlab import *

TAU, LAM = 64., 8.


def B_of(z, kind, g, c):
    lo, mi, hi = z[0], z[1], z[2]
    b = mi + .5 * hi
    if kind == "minus": return b - g * lo
    if kind == "minuspos": return b - g * max(0., lo)
    if kind == "gate": return b * (1 - g) if lo > c and b > 0 else b
    if kind == "high": return mi + g * hi
    if kind == "squash": return g * math.tanh(b / g)
    if kind == "both": return min(b, 0) + max(0, b) * (1 - g) - c * lo
    return b


def run(s, kind="prod", g=0., c=0., ahead=True):
    """memory.run with slow=(64, 8) and another snare evidence: z_mid is replaced so that mid + 0.5 high = B."""
    f = lambda z: None if z is None else [z[0], B_of(z, kind, g, c) - .5 * z[2], z[2], z[3], z[4]]
    t = dict(s, z=[f(z) for z in s["z"]], ahead=[[f(z) for z in A] for A in s["ahead"]])
    return memory.run(t, slow=(TAU, LAM), ahead=ahead)


def job(a):
    return [score(s, run(s, *a)) for s in DATA], [score(s, run(s, *a, ahead=False)) for s in DATA]


def init():
    global DATA
    DATA = load_all()


if __name__ == "__main__":
    cfg = [("prod", 0., 0.)] + [("minus", g, 0.) for g in (.1, .2, .3, .5, .7, 1.)] + [("minuspos", g, 0.) for g in (.3, .6, 1.)] \
        + [("gate", g, c) for g in (.5, 1.) for c in (0., .5, 1.)] + [("high", g, 0.) for g in (0., .25, .75, 1.)] \
        + [("squash", g, 0.) for g in (1., 2.)] + [("both", g, c) for g in (.3, .6) for c in (.2, .4)]
    with Pool(12, init) as p: X = np.array(p.map(job, cfg))
    for k, x in zip(cfg, X):
        print(f"{x[0].mean():5.1f} | no ahead {x[1].mean():5.1f} | {str(k):24s} | " + " ".join(f"{t}:{v:.0f}" for t, v in zip(OPEN, x[0])))
    Y = X[:, 0]; print("leave-one-song-out", round(np.mean([Y[np.argmax(np.delete(Y, j, 1).mean(1)), j] for j in range(10)]), 1))
