"""One moment worked through (Another One Bites The Dust, near 102 s) and the time the rule costs per tick."""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from candidate_as_graded import LEVELS, LONG, SHORT, NewPartAudioAnalyzer
z = np.load("research/scoreboard/output/NewPartAudioAnalyzer/13.npz", allow_pickle=True)
i = [k for k in np.flatnonzero(np.nan_to_num(z["section_change"]) > 0) if k > 95 * 60][0]
print("mark at %.2f s" % (i / 60))
tot = 0
for n in LEVELS:
    v = np.nan_to_num(z[n].astype(float)); now, before = v[i - SHORT * 6 + 1:i + 1].mean(), v[i - (SHORT + LONG) * 6 + 1:i - SHORT * 6 + 1].mean()
    tot += (now - before) ** 2; print(f"{n:12s} before {before:.2f} now {now:.2f} gap {now-before:+.2f} squared {(now-before)**2:.3f}")
print("distance %.3f" % tot ** .5)
a = NewPartAudioAnalyzer.__new__(NewPartAudioAnalyzer)
n = len(LEVELS); a._np_ring = np.zeros((SHORT + LONG, n)); a._np_block, a._np_now, a._np_before = np.zeros(n), np.zeros(n), np.zeros(n); a._np_clear()
rows = np.nan_to_num(np.stack([z[k] for k in LEVELS], 1).astype(float)); m = len(rows) // 6; rows = rows[: m * 6].reshape(m, 6, n).mean(1)
t0 = time.perf_counter()
for j, r in enumerate(rows):
    a._np_block[:] = r; a._np_since += 0.1; hit = a._np_push()
    if hit: print("replay mark %.1f s, score %.2f, usual distance %.3f" % ((j + 1) / 10, a.new_part_score, a._np_usual))
print("one block: %.3f ms (one tick in six)" % (1000 * (time.perf_counter() - t0) / m))
