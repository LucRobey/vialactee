"""Clue weights once the count has a habit (memory.py). OPEN tracks. Then leave-one-song-out over all of them."""
import memory
from memory import *

if __name__ == "__main__":
    base = (.3, 1., .5, .4, .2)
    cfg = [{}]
    for slow in (None, (48, 8), (64, 6), (64, 8), (64, 12), (96, 8)):
        for low, high, chg, notes in itertools.product((.3, .5), (.5, .8), (.3, .4, .6), (.2, .3, .4)):
            cfg.append(dict(w=(low, 1., high, chg, notes), slow=slow))
    for wa in (.35, .7, 1.): cfg.append(dict(slow=(64, 8), w_ahead=wa))
    for c in (2., 4.): cfg.append(dict(slow=(64, 8), clip=c))
    R, N = table(cfg, top=14)
    k = [i for i, c in enumerate(cfg) if c.get("w", base) == base or not c]
    print("\nproduction's clue weights:")
    for i in k: print(f"{R[i].mean():5.1f} | no ahead {N[i].mean():5.1f} | {cfg[i]}")
    for lab_, idx in (("all settings", np.arange(len(cfg))), ("habit only, production's clue weights", np.array(k))):
        got = [R[idx[np.argmax(np.delete(R[idx], j, 1).mean(1))], j] for j in range(10)]
        print(f"leave-one-song-out, {lab_}: {np.mean(got):.1f} (production {R[0].mean():.1f})", np.round(got).astype(int))
    for notes in (.2, .3, .4):
        for s_ in (None, (64, 8)):
            i = cfg.index(dict(w=(.3, 1., .5, .4, notes), slow=s_)); print("notes", notes, s_, f"{R[i].mean():.1f} no ahead {N[i].mean():.1f}", np.round(R[i]).astype(int))
