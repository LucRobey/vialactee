"""Candidate of run 2026-12-09_beat_misses (work list M29): on doubled slow songs, pick the half of the beats to play by
the hats AND the kick, not by the hats alone.

Production (music/BeatPlanner.py, M20) plays every other planned beat on those songs, the half j whose running mean of

    f_i = log10(max over |k - b_i| <= 3 of  sum_{b=20..31} dE_b(k)  + 1e-3)                    hats and snares

is larger. On Come Together the two halves are nearly tied on that, and the choice flips to the "and". Here

    f_i = log10(max of the rises of bands 20..31, + 1e-3)  +  log10(max of the rises of bands 0..3, + 1e-3)

so the half chosen is the one where hats x kick is larger. Everything else is production's.

Real-time (AXIOM-02): one more ring of RING ticks, created in __init__.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.BeatPlanner import FPS, HALF_MIN_BPM, HALF_SHARE, HIGH_NEAR, PARITY_TAU, RING, BeatPlanner
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

LOW_N: int = 4                  # bands 0..3: kick and bass


class HatKickBeatPlanner(BeatPlanner):
    """Production's planner; the half of the beats played is chosen on hats and kick together."""

    def __init__(self, enabled: bool = True) -> None:
        self._lo = np.zeros(RING)          # low-band rise of each tick
        super().__init__(enabled)

    def reset(self) -> None:
        super().reset()
        self._lo.fill(0.0)

    def _plan(self, now: float, rises: Any, bpm: float, half: bool = False) -> None:
        s = 0.0
        for b in range(LOW_N):
            s += float(rises[b])
        self._lo[self._n % RING] = s
        super()._plan(now, rises, bpm, half)

    def _played_half(self, b: int, Tb: float) -> bool:
        j = self._parity % 2
        self._parity += 1
        hi = lo = 0.0
        for t in range(max(0, b - HIGH_NEAR, self._n - RING), min(self._n, b + HIGH_NEAR + 1)):
            hi = max(hi, float(self._hi[t % RING]))
            lo = max(lo, float(self._lo[t % RING]))
        f = math.log10(hi + 1e-3) + math.log10(lo + 1e-3)
        self._Mn[j] += 1
        self._M[j] = f if self._Mn[j] == 1 else self._M[j] + (f - self._M[j]) / PARITY_TAU
        if not (self._H[b % RING] > HALF_SHARE and 60.0 * FPS / max(Tb, 1e-6) >= HALF_MIN_BPM
                and self._Mn[0] > 0 and self._Mn[1] > 0):
            return True
        return j == (0 if self._M[0] >= self._M[1] else 1)


class HatKickHalfAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model; doubled slow songs play the half of the beats with more hats and kick (M29)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._beats = HatKickBeatPlanner(self.PLANNED_BEATS)
