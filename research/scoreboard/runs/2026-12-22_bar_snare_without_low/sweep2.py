"""Around the two ideas that gained in sweep.py: the low hit taken off the snare, and a soft limit; and both together."""
import sweep
from sweep import *
_old = sweep.B_of


def B_of(z, kind, g, c):
    lo, b = z[0], z[1] + .5 * z[2]
    if kind == "pos+squash":
        b -= g * max(0., lo); return c * math.tanh(b / c)
    if kind == "from":                      # only the part of the low hit above c spreads
        return b - g * max(0., lo - c)
    return _old(z, kind, g, c)


sweep.B_of = B_of
if __name__ == "__main__":
    cfg = [("prod", 0., 0.)] + [("minuspos", g, 0.) for g in (.8, .9, 1., 1.1, 1.25, 1.5, 2.)] + [("from", g, c) for g in (1., 1.5, 2.) for c in (.3, .6)] \
        + [("pos+squash", g, c) for g in (.6, 1., 1.5) for c in (1., 1.5, 2.)] + [("squash", c, 0.) for c in (.5, .75, 1.5)]
    with Pool(12, init) as p: X = np.array(p.map(job, cfg))
    for k, x in zip(cfg, X):
        print(f"{x[0].mean():5.1f} | no ahead {x[1].mean():5.1f} | {str(k):26s} | " + " ".join(f"{t}:{v:.0f}" for t, v in zip(OPEN, x[0])))
    Y = X[:, 0]; print("leave-one-song-out", round(np.mean([Y[np.argmax(np.delete(Y, j, 1).mean(1)), j] for j in range(10)]), 1))
    print("without Roadgame:", [(k, round(float(np.delete(x[0], 7).mean()), 1)) for k, x in zip(cfg, X)])
