"""Candidate of run 2026-12-22_bar_downbeat_memory (work list M30): the bar count keeps a habit.

Production's counter (music/BarPositionSignal.py) allows a 1% chance per beat that the count jumped, so it forgets
anything older than a few beats and changes its mind in a passage whose clues are weak or misleading. Here each position
also keeps the fading mean H of its evidence over about HABIT_BEATS beats, moved on with the count at each beat:

    H(p) = (1 - 1/HABIT_BEATS) * H(p - 1) + e(p) / HABIT_BEATS
    position = the best of  S(p) + W_HABIT * H(p) + look-ahead

It needs no future audio. `_beat` is production's with the lines that use H added.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from music.BarPositionSignal import CAP_S, FPS, INSERT_R, N_GAPS, RESET_S, SKIP_R, W_AHEAD, BarPositionSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

HABIT_BEATS: float = 64.0   # the habit fades with this time constant, in beats (16 bars)
W_HABIT: float = 8.0        # its weight: a habit of 1 counts as much as 8 of evidence


class HabitBarSignal(BarPositionSignal):
    """BarPositionSignal plus the habit."""

    def __init__(self, lookahead_seconds: float) -> None:
        self._H = np.zeros(4, dtype=np.float64)
        self._H8 = np.zeros(8, dtype=np.float64)
        super().__init__(lookahead_seconds)

    def _new_count(self) -> None:
        super()._new_count()
        self._H.fill(0.0)
        self._H8.fill(0.0)

    @staticmethod
    def _fade(H: np.ndarray, tmp: np.ndarray, step: int) -> None:
        """The habit moves on by `step` positions and fades."""
        n = len(H)
        for p in range(n):
            tmp[p] = H[(p - step) % n]
        np.multiply(tmp, 1.0 - 1.0 / HABIT_BEATS, out=H)

    def _beat(self, now: float, ahead_s: float) -> None:
        """Count the beat that reaches the speakers ahead_s from now."""
        t_beat = now + ahead_s
        if self._last is not None and t_beat - self._last > RESET_S:
            self._new_count()
        gap = None if self._last is None else (t_beat - self._last) * FPS
        if gap is not None:
            self._gaps[self._ngaps % N_GAPS] = gap
            self._ngaps += 1
        m = min(self._ngaps, N_GAPS)
        if m > 0:
            srt = self._sorted[:m]
            np.copyto(srt, self._gaps[:m])
            srt.sort()
            ibi = 0.5 * (srt[(m - 1) // 2] + srt[m // 2])
        else:
            ibi = 30.0
        ibi = min(60.0, max(12.0, ibi))
        h = int(ibi)
        S, S8 = self._S, self._S8
        if gap is not None:
            r = gap / ibi
            step = 0 if r < INSERT_R else (2 if r > SKIP_R else 1)
            self._move(S, self._tmp, step)
            self._move(S8, self._tmp8, step)
            self._fade(self._H, self._tmp, step)
            self._fade(self._H8, self._tmp8, step)
        a = self._speaker_entry(now) + int(round(ahead_s * FPS))
        if self._features(a, h):
            for i in range(4):
                self._z[i].push(float(self._feat[i]))
            if self._notes >= 0.0:
                self._nz.push(self._notes)
            self._evidence()
            S += self._e
            np.maximum(S, S.max() - CAP_S, out=S)
            for p in range(4):
                S8[2 * p] += self._e[p]                     # odd states: a beat between two true beats, no evidence
            np.maximum(S8, S8.max() - CAP_S, out=S8)
            for p in range(4):
                self._H[p] += self._e[p] / HABIT_BEATS
                self._H8[2 * p] += self._e[p] / HABIT_BEATS
        # Both counts are updated on every beat; only the one shown reads the beats ahead. In the eight-beat count a
        # beat k steps ahead lands on state (p + k) % 8, which carries evidence only when it is even (a true beat).
        n = 8 if self.half else 4
        look = self._look8 if self.half else self._look
        look.fill(0.0)
        K = int((self.lookahead_seconds * FPS - 2 * ibi) // ibi)
        for k in range(1, K + 1):
            if not self._features(int(round(a + k * ibi)), h):
                break
            self._evidence()
            for p in range(n):
                q = (p + k) % n
                if n == 4:
                    look[p] += W_AHEAD * self._e[q]
                elif q % 2 == 0:
                    look[p] += W_AHEAD * self._e[q // 2]
        np.add(S8 if self.half else S, look, out=look)
        H, w = (self._H8, 2.0 * W_HABIT) if self.half else (self._H, W_HABIT)     # in eights a position is fed every other beat
        for p in range(n):
            look[p] += w * H[p]
        self._pos = int(np.argmax(look)) // 2 + 1 if self.half else int(np.argmax(look)) + 1
        self._last = t_beat


class HabitBarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer whose bar count keeps a habit (M30)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._bar_position = HabitBarSignal(self.lookahead_seconds)
