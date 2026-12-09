"""Beats found, beats right, F1 and tempo per open track, candidate against production, from the run's open_scores.json.

PY research/scoreboard/runs/2026-12-09_subbeat_comb/summarize.py [label]
Appends one line per grade to variants.txt in the run folder (the record of every variant).
"""
import json
import os
import sys
from pathlib import Path

RUN = Path(__file__).resolve().parent
d = json.loads((RUN / "open_scores.json").read_text(encoding="utf-8"))
C, P = "AccentCombAudioAnalyzer", "MultiBandOnsetAudioAnalyzer"
m = d["models"]
label = sys.argv[1] if len(sys.argv) > 1 else "?"
tot = {k: [0.0, 0.0] for k in ("bpm", "beat", "found", "right", "bar")}
print(f"{'id':3} | bpm P->C | beat F1 P->C | found P->C | right P->C | bar P->C")
for tid in sorted(m[C]):
    s, q = m[C][tid]["signals"], m[P][tid]["signals"]
    row = []
    for key, sig, fld in (("bpm", "bpm", None), ("beat", "beat", None), ("found", "beat", "found"),
                          ("right", "beat", "right"), ("bar", "bar_position", None)):
        a = q[sig]["detail"][fld] if fld else q[sig]["all"]
        b = s[sig]["detail"][fld] if fld else s[sig]["all"]
        a = 0.0 if a is None else 100 * a
        b = 0.0 if b is None else 100 * b
        tot[key][0] += a
        tot[key][1] += b
        row.append(f"{a:5.1f}->{b:5.1f}")
    print(f"{tid:3} | " + " | ".join(row))
n = len(m[C])
mean = {k: (v[0] / n, v[1] / n) for k, v in tot.items()}
line = (f"{label}: " + ", ".join(f"{k} {a:.1f}->{b:.1f}" for k, (a, b) in mean.items())
        + "  env " + " ".join(f"{k}={os.environ.get(k, '-')}" for k in ("SBC_HALF", "SBC_QUARTER", "SBC_OCT", "SBC_CONF")))
print(line)
with open(RUN / "variants.txt", "a", encoding="utf-8") as f:
    f.write(line + "\n")

