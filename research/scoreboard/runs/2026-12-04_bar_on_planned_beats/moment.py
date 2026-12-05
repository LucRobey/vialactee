"""One moment of Sucker for Pain (open track 11): the two counts side by side on four of our beats.

    PY research/scoreboard/runs/2026-12-04_bar_on_planned_beats/moment.py
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tune_bar as tb  # noqa: E402
from tune_bar import FINAL, Z, ZV, beat_features, evidence, load  # noqa: E402

d = [x for x in load() if x["id"] == "11"][0]
pb = d["pb"]
gaps = np.diff(pb, prepend=pb[0] - 30)
ibi = np.clip(np.array([np.median(gaps[max(1, j - 7):j + 1]) if j > 0 else 30.0 for j in range(len(pb))]), 12, 60)
with np.load(tb.BASE_REC / "11.npz", allow_pickle=True) as z:
    bpm_rec = np.nan_to_num(z["bpm"].astype(float))
f = beat_features(d, pb, ibi)
zs = {k: Z(FINAL["z_tau"]) for k in f if k != "vec"}
eps = FINAL["eps"]
S4, S8 = np.zeros(4), np.zeros(8)
t0 = 60.0
shown = 0
for j in range(len(pb)):
    for k in zs:
        zs[k].push(f[k][j])
    if j > 0:
        r = gaps[j] / ibi[j]
        st = 0 if r < FINAL["ins_r"] else (2 if r > FINAL["skip_r"] else 1)
        S4 = np.logaddexp(np.roll(S4, st) + np.log(1 - eps), np.log(eps / 3) + np.logaddexp.reduce(S4)); S4 -= S4.max()
        S8 = np.logaddexp(np.roll(S8, st) + np.log(1 - eps), np.log(eps / 7) + np.logaddexp.reduce(S8)); S8 -= S8.max()
    e = evidence(f, j, zs, FINAL)
    e8 = np.zeros(8); e8[0::2] = e
    S4 = np.maximum(S4 + e, (S4 + e).max() - FINAL["cap"])
    S8 = np.maximum(S8 + e8, (S8 + e8).max() - FINAL["cap"])
    if pb[j] / 60.0 >= t0 and shown < 4:
        shown += 1
        tt = pb[j] / 60.0
        i = int(np.argmin(np.abs(d["all_t"] - tt)))
        k = int(np.argmin(np.abs(d["bt"] - tt)))
        on_truth = abs(d["bt"][k] - tt) < 0.07
        ratio = bpm_rec[pb[j]] / (3600.0 / ibi[j])
        print(f"our beat at {tt:.2f} s (interval {ibi[j]:.0f} ticks = {3600 / ibi[j]:.0f} BPM; reported tempo {bpm_rec[pb[j]]:.1f}, ratio {ratio:.2f})"
              f"  truth: {'beat ' + str(d['bp'][k]) if on_truth else 'no truth beat here (between two)'}")
        print(f"   evidence e = {' '.join(f'{v:+.2f}' for v in e)}")
        print(f"   4-count S = {' '.join(f'{v:+.1f}' for v in S4)} -> position {int(np.argmax(S4)) + 1}")
        print(f"   8-count S = {' '.join(f'{v:+.1f}' for v in S8)} -> state {int(np.argmax(S8))}, position {int(np.argmax(S8)) // 2 + 1}")
