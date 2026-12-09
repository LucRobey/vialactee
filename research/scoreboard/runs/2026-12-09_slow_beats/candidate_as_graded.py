"""Candidate of run 2026-12-09_slow_beats (work list M20): on slow songs whose beats run at double speed, play every
other planned beat, the half that carries the hats and snares.

Production (music/BeatPlanner.py) plans beats at the analyzer's tempo. On a slow song played with eighth notes
(Come Together, Sucker for Pain: about 84 BPM) that tempo is double, every true beat is found, and half of the beats
played fall between two true beats. The octave judge (music/TempoOctaveJudge.py) already reports half that tempo in
`bpm`; the beats did not follow.

Here, when a planned beat is committed (at arrival time, about 3 s after its audio was heard):

    h(k)   = 1 if the judge says half at tick k, else 0
    H(k)   = H(k-1) + (h(k) - H(k-1)) / (HALF_TAU_S * 60)          running share of "half" over about 15 s
    f_i    = log10( max over |k - b_i| <= 3 of  sum_{b=20..31} dE_b(k)  + 1e-3 )   high-band rise at beat i
    M_j    = M_j + (f_i - M_j) / PARITY_TAU_BEATS     for the half j = i mod 2 (running mean over ~16 of its beats)
    halve  = H(b_i) > 0.5  and  60 * 60 / T(b_i) >= MIN_BPM                         (T: the planner's period, ticks)
    beat i is played unless halve and j != argmax(M_0, M_1)

Everything else (onsets, period, chain, playing at speaker time, phase) is production's. Since the queue then holds
only the beats played, the phase and tempo handed to `bar_position` follow them, and it counts them in fours.

Real-time (AXIOM-02): two more rings of RING ticks created in __init__; scalar maths per tick and per beat.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.BeatPlanner import FPS, MIN_GAP_R, QUEUE, RING, BeatPlanner
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

HALF_TAU_S: float = 15.0        # the judge's "half" is averaged over about this long...
HALF_SHARE: float = 0.5         # ...and must hold more than this share of it
MIN_BPM: float = 140.0          # only beats this fast are halved (the judge's own bound)
HIGH = (20, 32)                 # bands whose rise tells the half that carries hats and snares
NEAR: int = 3                   # the rise of a beat: the largest within this many ticks either side
PARITY_TAU_BEATS: float = 16.0  # running mean over about this many beats of each half


class HalvingBeatPlanner(BeatPlanner):
    """Production's planner; while the song is judged doubled, commits only the half of the beats with more high-band
    rise."""

    def __init__(self, enabled: bool = True) -> None:
        self._hi = np.zeros(RING)          # high-band rise per arrival tick
        self._H = np.zeros(RING)           # running share of the judge's "half" per arrival tick
        super().__init__(enabled)

    def reset(self) -> None:
        super().reset()
        self._hi.fill(0.0)
        self._H.fill(0.0)
        self._h = 0.0
        self._a = None
        self._i = 0                        # beats committed by the chain (played or not): their parity
        self._M = [0.0, 0.0]
        self._Mn = [0, 0]

    def play(self, a: Any, now: float, count: int) -> None:
        self._a = a
        super().play(a, now, count)

    def _plan(self, now: float, rises: Any, bpm: float) -> None:
        w = self._n % RING
        s = 0.0
        for b in range(HIGH[0], min(HIGH[1], len(rises))):
            s += float(rises[b])
        self._hi[w] = s
        judge = getattr(self._a, "_octave", None) if self._a is not None else None
        h = 1.0 if (judge is not None and judge.half) else 0.0
        self._h += (h - self._h) / (HALF_TAU_S * FPS)
        self._H[w] = self._h
        super()._plan(now, rises, bpm)

    def _high_at(self, b: int) -> float:
        m = 0.0
        for k in range(max(0, b - NEAR, self._n - RING), min(self._n, b + NEAR + 1)):
            m = max(m, self._hi[k % RING])
        return math.log10(m + 1e-3)

    def _commit(self, k: int, T: float) -> None:
        """Production's commit, with every other beat left out while the song is judged doubled."""
        cut = k + 1 - self._lag
        if cut <= self._bound:
            return
        a = max(0, k - int(round(T)))
        s = a % RING
        b = a + int(np.argmax(self._C[s:s + (k - a + 1)]))
        m = 0
        while b >= self._bound and b >= 0 and k - b < RING:
            if b < cut:
                self._chain[m] = b
                m += 1
            b = int(self._P[b % RING])
        for i in range(m - 1, -1, -1):
            b = int(self._chain[i])
            Tb = self._T[b % RING]
            if self._last_beat_tick < 0 or b - self._last_beat_tick >= MIN_GAP_R * Tb:
                j = self._i % 2
                self._i += 1
                f = self._high_at(b)
                self._Mn[j] += 1
                self._M[j] = f if self._Mn[j] == 1 else self._M[j] + (f - self._M[j]) / PARITY_TAU_BEATS
                self._last_beat_tick = b
                halve = (self._H[b % RING] > HALF_SHARE and 60.0 * FPS / max(Tb, 1e-6) >= MIN_BPM
                         and self._Mn[0] > 0 and self._Mn[1] > 0)
                if halve and j != (0 if self._M[0] >= self._M[1] else 1):
                    continue
                if self._q_n < QUEUE:
                    self._q[(self._q_r + self._q_n) % QUEUE] = self._tt[b % RING]
                    self._q_n += 1
        self._bound = cut
        self._C -= float(self._C[k % RING])


class HalfBeatAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model; on doubled slow songs the beats played are every other planned beat (M20)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._beats = HalvingBeatPlanner(self.PLANNED_BEATS)
