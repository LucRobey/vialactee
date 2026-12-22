"""One song on production's and the candidate's scale: the live recordings read at the truth beats, plus how many
beats sit at 0 and at 1 on the open songs.   PY .../moment.py"""
import json
from pathlib import Path
import numpy as np
REPO = Path(__file__).resolve().parents[4]
O = REPO / "research/scoreboard/output"
split = json.loads((REPO / "research/scoreboard/split.json").read_text())
Z = {}
for tid in split["open"]:
    b = json.loads((REPO / f"research/truth/tracks/{tid}.json").read_text(encoding="utf-8"))["beats"]
    b = [x for x in b if x["main"] and not x["no_beat"]]
    t = np.array([x["t"] for x in b]); s = np.array([x["strength"] for x in b], float)
    v = []
    for m in ("MultiBandOnsetAudioAnalyzer", "MapBeatStrengthAudioAnalyzer"):
        with np.load(O / m / f"{tid}.npz", allow_pickle=True) as z:
            x = z["beat_strength"].astype(float)
        v.append(x[np.clip(np.round(t * 60).astype(int), 0, len(x) - 1)])
    soft, hard = s < 0.5, s >= 0.99
    f = lambda q, w: "-" if not w.any() else f"{np.nanmean(q[w]):.2f}"
    print(tid, f"beats {len(t)} soft {soft.sum()} | soft beats {f(v[0], soft)} -> {f(v[1], soft)} | hard beats {f(v[0], hard)} -> {f(v[1], hard)}"
          f" | at 1: {np.mean(v[0] >= .999):.0%} -> {np.mean(v[1] >= .999):.0%} | at 0: {np.mean(v[0] <= 0):.0%} -> {np.mean(v[1] <= 0):.0%} | truth at 1 {np.mean(s >= .999):.0%}")
    if tid == "17":
        for i in [j for j in range(len(t)) if s[j] < .4 and v[0][j] > .4][:2] + [j for j in range(len(t)) if hard[j] and .6 < v[0][j] < .95][:1] + [j for j in range(len(t)) if hard[j] and v[0][j] > .99][:1]:
            print(f"   beat {t[i]:.2f} s truth {s[i]:.2f} production {v[0][i]:.3f} candidate {v[1][i]:.3f} level under loud hits {-20 + 17 * v[0][i]:.1f} dB")
