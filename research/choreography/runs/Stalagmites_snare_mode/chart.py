"""Share of the blue bars (at least half the pillar) that fall where neither drum tool hears a snare, song by song."""
import json
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
H = Path(__file__).parent; R = json.loads((H / "bars.json").read_text())
T = {t["id"]: t["file"].split(" - ")[0].split(" (")[0].replace(".mp3", "").replace("01-", "").replace("-", " ").rstrip("_") for t in json.loads(Path("research/analyzer_trials/tracks.json").read_text(encoding="utf-8"))["tracks"]}
f = lambda r, m: 100 * r[f"{m}|0.5"][2] / max(1, r[f"{m}|0.5"][0])
a = np.array([f(r, "Stalagmites_mode") for r in R]); b = np.array([f(r, "Stalagmites_snare_mode") for r in R]); o = np.argsort(b - a)[::-1]
fig, ax = plt.subplots(figsize=(9, 7.5), dpi=150); y = np.arange(len(R))
ax.hlines(y, b[o], a[o], color="#c9ced6", lw=3, zorder=1)
ax.scatter(a[o], y, s=60, color="#e07b39", label="Stalagmites today", zorder=2); ax.scatter(b[o], y, s=60, color="#2b6cb0", label="Test version with snare", zorder=3)
ax.set_yticks(y, [T[R[i]["id"]] for i in o]); ax.set_xlim(-2, 100); ax.set_xlabel("Blue bars with no snare behind them (%), lower is better")
ax.set_title("Blue bars thrown when there is no snare, whole songs", loc="left", fontweight="bold")
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.grid(axis="x", color="#eceff3"); ax.set_axisbelow(True); ax.legend(frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig(H / "stalagmites_blue_bars.png")
for i in o: print(T[R[i]["id"]], a[i].round(), b[i].round())
print("mean of songs", a.mean().round(1), b.mean().round(1))
