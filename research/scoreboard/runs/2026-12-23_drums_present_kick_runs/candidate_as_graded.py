"""Candidate of run 2026-12-23_drums_present_kick_runs (work list M34): are drums playing, yes or no?

In the seven songs the owner checked, the drums play exactly when the kick does. With s the instant the speakers play and L the
look-ahead (0 = real time), from the kicks confirmed by music/BandKickSignals.py and the drums level of music/DrumsLevelSignal.py:

    a kick counts when another one falls within NEAR_S of it
    before = last such kick at or before s        after = next such kick already heard, or s + L when there is none
    level  = mean of the drums level over WINDOW_S, centred on s, or the last WINDOW_S when the future is not known
    drums_present = (after - before < GAP_S)  and  (level > LEVEL)  and  not no_beat

It hears drums through their kick: a passage with hi-hats alone reads as no drums.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

GAP_S: float = 2.0
NEAR_S: float = 2.0
WINDOW_S: float = 2.0
LEVEL: float = 0.15
KEEP: int = 512


class DrumsPresent:
    def __init__(self, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        self._t: np.ndarray = np.zeros(KEEP)                         # kicks
        self._ok: np.ndarray = np.zeros(KEEP, dtype=bool)            # ...with another one near
        self._cap: int = int((self.lookahead_seconds + WINDOW_S) * 60 * 1.5) + 16
        self._time: np.ndarray = np.zeros(self._cap)
        self._level: np.ndarray = np.zeros(self._cap)
        self.reset()

    def reset(self) -> None:
        self._t.fill(0.0)
        self._ok.fill(False)
        self._n = self._next = 0
        self._before = -1e9
        self._w = self._head = self._tail = 0                        # levels written, added to the sum, taken off it
        self._sum = 0.0

    def _mean_level(self, now: float, s: float, value: float) -> float:
        cap = self._cap
        self._time[self._w % cap], self._level[self._w % cap] = now, value
        self._w += 1
        end = min(s + 0.5 * WINDOW_S, now)
        while self._head < self._w and self._time[self._head % cap] <= end:
            self._sum += float(self._level[self._head % cap])
            self._head += 1
        while self._tail < self._head and self._time[self._tail % cap] <= end - WINDOW_S:
            self._sum -= float(self._level[self._tail % cap])
            self._tail += 1
        return self._sum / max(1, self._head - self._tail)

    def update(self, now: float, dt: float, kicks: Any, level: float, signals: Any) -> None:
        while self._n < kicks.kick_count:
            t, i = kicks.kick_time(self._n), self._n
            near = i > 0 and t - self._t[(i - 1) % KEEP] <= NEAR_S
            if near:
                self._ok[(i - 1) % KEEP] = True
            self._t[i % KEEP], self._ok[i % KEEP] = t, near
            self._n = i + 1
        s = now - self.lookahead_seconds + 0.5 * min(max(dt, 0.0), 0.05)
        while self._next < self._n and self._t[self._next % KEEP] <= s:
            if self._ok[self._next % KEEP]:
                self._before = float(self._t[self._next % KEEP])
            self._next += 1
        mean = self._mean_level(now, s, level)
        if signals.loudness is None:                                 # the music has not reached the speakers yet
            return
        after = s + self.lookahead_seconds
        for i in range(self._next, self._n):
            if self._ok[i % KEEP]:
                after = float(self._t[i % KEEP])
                break
        signals.drums_present = bool(after - self._before < GAP_S and mean > LEVEL and not signals.no_beat)


class DrumsPresentAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `drums_present` slot."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._drums_present = DrumsPresent(self.lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_drums_present"):                          # the parent may call it while it is being built
            self._drums_present.reset()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        d = self._drums_level
        self._drums_present.update(current_time, dt, self._band_kick, float(d._value[d._write - 1]), self.signals)
