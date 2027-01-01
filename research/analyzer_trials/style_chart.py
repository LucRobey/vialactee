"""The answers of run_style.py on a folder of songs: a picture, and how many seconds of music they need.
    PY research/analyzer_trials/style_chart.py      (after: run_style.py <folder>) -> output/style/styles.png"""
import re
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from run_style import FAMILIES, OUT, WINDOW_S, classes, shares

COLOURS = ("#257de0", "#f47230", "#00b894", "#f2a600", "#c2c2c2")
F = [f for f in sorted(OUT.glob("*.npz")) if not re.match(r"\d\d (?!-)", f.stem) and not f.stem.endswith("_1")]
P = [np.load(f)["p"] for f in F]
W = [shares(p) for p in P]
FULL = [int(w.mean(0).argmax()) for w in W]

print(len(F), "songs;", dict(zip(FAMILIES, np.bincount(FULL, minlength=5).tolist())))
print("seconds heard | same answer as the whole song: first seconds of the song, anywhere in it | changes of answer a minute")
for s in (2, 6, 10, 20, 30, 45, 60):
    k, first, anywhere, moves = max(1, round(s / WINDOW_S)), [], [], []
    for w, a in zip(W, FULL):
        c = np.vstack([np.zeros(5), np.cumsum(w, 0)])
        said = (c[k:] - c[:-k]).argmax(1)
        first.append(said[0] == a); anywhere.append((said == a).mean()); moves.append((np.diff(said) != 0).sum() / (len(w) * WINDOW_S / 60))
    print(f"{s:3d} | {np.mean(first):.0%} {np.mean(anywhere):.0%} | {np.mean(moves):.1f}")

names = [c.split("---")[1] for c in classes()]
order = sorted(range(len(F)), key=lambda i: (FULL[i], -W[i].mean(0)[FULL[i]]))
fig, ax = plt.subplots(figsize=(10, 17), dpi=170)
y, ticks = 0.0, []
for n, i in enumerate(order):
    if n and FULL[i] != FULL[order[n - 1]]:
        y += 0.8
    left = 0.0
    for v, col in zip(100 * W[i].mean(0), COLOURS):
        ax.barh(y, v, left=left, height=0.72, color=col, edgecolor="white", linewidth=1.2); left += v
    top = np.argsort(-P[i].mean(0))[:2]
    ax.text(101.5, y, ", ".join(names[j] for j in top), va="center", fontsize=8.5, color="#666666")
    ticks.append((y, re.sub(r"( - .*(Remaster|Live|Edit|From).*| \(.*|^01-)", "", F[i].stem).replace("_", "")[:34])); y += 1
ax.set_yticks([t[0] for t in ticks], [t[1] for t in ticks], fontsize=9, color="#191919")
ax.invert_yaxis(); ax.set_ylim(y - 0.4, -0.6); ax.set_xlim(0, 100); ax.tick_params(length=0)
ax.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"], color="#666666", fontsize=9); ax.xaxis.tick_top()
for s in ax.spines.values(): s.set_visible(False)
fig.suptitle("What style does the network hear? Your songs, grouped by its answer", x=0.03, y=0.988, ha="left", fontsize=14, color="#191919", weight="bold")
fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in COLOURS], ["Rock and roll", "Pop", "Electro", "Techno", "Other (soul, hip-hop, reggae, folk, jazz...)"], loc="upper left", bbox_to_anchor=(0.025, 0.978), ncol=5, frameon=False, fontsize=9.5, labelcolor="#191919")
fig.text(0.985, 0.957, "Closest precise styles", ha="right", fontsize=9, color="#666666")
fig.subplots_adjust(left=0.255, right=0.76, top=0.945, bottom=0.01)
fig.savefig(OUT / "styles.png", facecolor="white"); print(OUT / "styles.png")
