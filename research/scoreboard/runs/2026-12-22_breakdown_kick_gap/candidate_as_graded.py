"""Candidate of run 2026-12-22_breakdown_kick_gap (work list M35): the kick has left, the music goes on.

The kicks are those production confirms (music/BandKickSignals.py). A kick is steady when at least STEADY kicks, itself
included, fall within NEAR_S of it; stray hits in a calm passage are not. With s the instant the speakers play:

    before = last steady kick at or before s        after = next steady kick known, or s + look-ahead when none is known
    breakdown = (after - before >= GAP_S)  and  a steady kick was heard before  and  the music is not silent

It cannot know that the kick will come back, so the end of a song after the last kick reads as a breakdown.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

GAP_S: float = 4.0
STEADY: int = 4
NEAR_S: float = 4.0
KEEP: int = 512


class Breakdown:
    def __init__(self, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        self._t: np.ndarray = np.zeros(KEEP)
        self._near: np.ndarray = np.zeros(KEEP, dtype=np.int64)
        self.reset()

    def reset(self) -> None:
        self._t.fill(0.0)
        self._near.fill(0)
        self._n = 0                 # kicks taken so far
        self._next = 0              # first kick the speakers have not reached
        self._before = -1.0         # last steady kick the speakers have played, -1 before the first

    def _take(self, t: float) -> None:
        """A new kick: it is near the kicks of the last NEAR_S, and they are near it."""
        i, count = self._n, 1
        j = i - 1
        while j >= 0 and i - j < KEEP and t - self._t[j % KEEP] <= NEAR_S:
            self._near[j % KEEP] += 1
            count += 1
            j -= 1
        self._t[i % KEEP], self._near[i % KEEP] = t, count
        self._n = i + 1

    def update(self, now: float, dt: float, kicks: Any, signals: Any) -> None:
        while self._n < kicks.kick_count:
            self._take(kicks.kick_time(self._n))
        s = now - self.lookahead_seconds + 0.5 * min(max(dt, 0.0), 0.05)
        while self._next < self._n and self._t[self._next % KEEP] <= s:
            if self._near[self._next % KEEP] >= STEADY:
                self._before = float(self._t[self._next % KEEP])
            self._next += 1
        if signals.loudness is None:                    # the music has not reached the speakers yet
            return
        after = s + self.lookahead_seconds
        for i in range(self._next, self._n):
            if self._near[i % KEEP] >= STEADY:
                after = float(self._t[i % KEEP])
                break
        signals.breakdown = bool(self._before >= 0.0 and after - self._before >= GAP_S and signals.loudness > 0.0)


class BreakdownAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `breakdown` slot (M35)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._breakdown = Breakdown(self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._breakdown.update(current_time, dt, self._band_kick, self.signals)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_breakdown"):
            self._breakdown.reset()
