"""Where the count is off, by how many beats, and what each clue says there. Exact replay, OPEN tracks."""
from beatlab import *


def segs(s, pos):
    g, ok = s["g"], s["ok"]; e = np.where(g >= 0, pos[np.maximum(g, 0)] - s["bp"], 9) % 4
    out = []
    for j in np.flatnonzero(ok):
        if out and out[-1][0] == e[j]: out[-1][2] = s["bt"][j]; out[-1][3] += 1
        else: out.append([int(e[j]), s["bt"][j], s["bt"][j], 1])
    return [f"{o:+d}" .replace("+3", "-1") + f":{a:.0f}-{b:.0f}s({n})" for o, a, b, n in out if n >= 6]


if __name__ == "__main__":
    for s in load_all():
        pos = count(s)
        print(s["id"], f"{score(s, pos):.0f}", " ".join(segs(s, pos)))
        bp = np.where(s["ok"], s["bp"], 0); d = np.diff(bp); 
        j = [k for k in range(len(d)) if bp[k] and bp[k + 1] and (bp[k + 1] - bp[k]) % 4 != 1]
        print("    truth jumps at", [round(float(s["bt"][k]), 1) for k in j][:20], "unchecked beats", int(np.sum(~s["ok"])), "gap/beat med", round(float(np.median(np.diff(s["bt"]))), 3))
