"""
research/experiments/models/BarLiveAudioAnalyzer.py - Candidate of the music lab: `bar_position` without the look-ahead.

Run research/scoreboard/runs/2026-12-29_bar_position_live (work list M49). music/BarPositionSignal.py measures a beat from the sound up to
two beats after it. With a look-ahead that sound is already there; with live sound it is not, the beat was never measured, and the count
had no evidence at all. Here a beat that cannot be measured yet waits:

    at each beat the count moves on by s (0, 1 or 2) positions;  T = sum of the s so far
    beat b waits until two intervals after it have been heard, then its evidence e_b is added to position p + (T now - T at b)

With the look-ahead no beat ever waits and nothing changes.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music import BarPositionSignal as B
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

WAITING: int = 6        # beats that may wait; a beat older than that is given up


class BarPositionLive(B.BarPositionSignal):
    def _new_count(self) -> None:
        super()._new_count()
        self._turn = 0
        self._waiting: list = []

    def _measure(self, entry: int, h: int, turn: int) -> None:
        """Add the evidence of the beat at `entry`, counted when the turn was `turn`."""
        if not self._features(entry, h):
            return
        for i in range(4):
            self._z[i].push(float(self._feat[i]))
        if self._notes >= 0.0:
            self._nz.push(self._notes)
        self._evidence()
        moved = self._turn - turn
        for p in range(4):
            e, q, q8 = self._e[p], (p + moved) % 4, (2 * p + moved) % 8
            self._S[q] += e
            self._S8[q8] += e
            self._H[q] += e / B.HABIT_BEATS
            self._H8[q8] += e / B.HABIT_BEATS
        np.maximum(self._S, self._S.max() - B.CAP_S, out=self._S)
        np.maximum(self._S8, self._S8.max() - B.CAP_S, out=self._S8)

    def _beat(self, now: float, ahead_s: float) -> None:
        t_beat = now + ahead_s
        if self._last is not None and t_beat - self._last > B.RESET_S:
            self._new_count()
        gap = None if self._last is None else (t_beat - self._last) * B.FPS
        if gap is not None:
            self._gaps[self._ngaps % B.N_GAPS] = gap
            self._ngaps += 1
        m = min(self._ngaps, B.N_GAPS)
        ibi = 30.0
        if m > 0:
            srt = self._sorted[:m]
            np.copyto(srt, self._gaps[:m])
            srt.sort()
            ibi = 0.5 * (srt[(m - 1) // 2] + srt[m // 2])
        ibi = min(60.0, max(12.0, ibi))
        h = int(ibi)
        if gap is not None:
            r = gap / ibi
            step = 0 if r < B.INSERT_R else (2 if r > B.SKIP_R else 1)
            self._move(self._S, self._tmp, step)
            self._move(self._S8, self._tmp8, step)
            self._fade(self._H, self._tmp, step)
            self._fade(self._H8, self._tmp8, step)
            self._turn += step
        a = self._speaker_entry(now) + int(round(ahead_s * B.FPS))
        self.counted, self.beat_entry, self.interval = self.counted + 1, a, h
        self._waiting.append((a, h, self._turn))
        while self._waiting and self._waiting[0][0] + B.NOTE_BEATS * self._waiting[0][1] <= self._n - 1:
            self._measure(*self._waiting.pop(0))
        if len(self._waiting) > WAITING:
            self._waiting.pop(0)
        n = 8 if self.half else 4
        look = self._look8 if self.half else self._look
        look.fill(0.0)
        for k in range(1, int((self.lookahead_seconds * B.FPS - 2 * ibi) // ibi) + 1):
            if not self._features(int(round(a + k * ibi)), h):
                break
            self._evidence()
            for p in range(n):
                q = (p + k) % n
                if n == 4:
                    look[p] += B.W_AHEAD * self._e[q]
                elif q % 2 == 0:
                    look[p] += B.W_AHEAD * self._e[q // 2]
        np.add(self._S8 if self.half else self._S, look, out=look)
        H, w = (self._H8, 2.0 * B.W_HABIT) if self.half else (self._H, B.W_HABIT)
        for p in range(n):
            look[p] += w * H[p]
        self._pos = int(np.argmax(look)) // 2 + 1 if self.half else int(np.argmax(look)) + 1
        self._last = t_beat


class BarLiveAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose bar count also works with live sound."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._bar_position = BarPositionLive(self.lookahead_seconds)
