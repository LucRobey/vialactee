"""Candidate of run 2026-12-22_other_level_mid (work list M37): the level of the guitars, synths and keyboards.

A chord is held, a drum hit dies away. P_b is the power of band b (the square of the front end's value), b = 3..12, about 280 to 1740 Hz:

    held = sum over b of  min( P_b over the last HOLD_TICKS ticks )       a drum hit is gone, a held note stays
    v    = 10 log10(held + 1),  smoothed with a time constant SMOOTH_S
    other_level = clip((v - LOW_DB) / (HIGH_DB - LOW_DB), 0, 1)           fixed scale, no automatic gain

A voice in the same bands is heard too. The smallest value and the smoothing make it late by about LAG_S; while there is a look-ahead the
slot is released that much earlier. Without look-ahead it would simply be that late. Nothing else uses the future.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

FIRST_BAND: int = 2          # counted from 0: bands 3 to 12 of 32
LAST_BAND: int = 11
HOLD_TICKS: int = 9
SMOOTH_S: float = 0.05
LAG_S: float = 0.12
LOW_DB: float = 30.0         # in dB of the front end's band values, not of full scale
HIGH_DB: float = 65.0


class OtherLevel:
    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.lookahead_seconds: float = float(lookahead_seconds)
        n = LAST_BAND - FIRST_BAND + 1
        self._power: np.ndarray = np.zeros((HOLD_TICKS, n))
        self._least: np.ndarray = np.zeros(n)
        self._cap: int = max(16, int(self.lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap)
        self._value: np.ndarray = np.zeros(self._cap)
        self.reset()

    def reset(self) -> None:
        self._power.fill(0.0)
        self._smooth = 0.0
        self._tick = self._write = self._read = self._count = 0

    def _level(self, dt: float) -> float:
        np.square(self.ingestion.multiband_fft_values[FIRST_BAND:LAST_BAND + 1], out=self._power[self._tick])
        self._tick = (self._tick + 1) % HOLD_TICKS
        np.minimum.reduce(self._power, axis=0, out=self._least)
        held = float(self._least.sum())
        v = 10.0 * math.log10(held + 1.0) if held > 0.0 else 0.0        # also catches NaN
        self._smooth += (1.0 - math.exp(-max(dt, 0.0) / SMOOTH_S)) * (v - self._smooth)
        return max(0.0, min(1.0, (self._smooth - LOW_DB) / (HIGH_DB - LOW_DB)))

    def update(self, now: float, dt: float, signals: Any) -> None:
        w = self._write
        self._time[w], self._value[w] = now, self._level(dt)
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:
            self._read = (self._read + 1) % self._cap
        due = max(0.0, self.lookahead_seconds - LAG_S) - 0.5 * min(max(dt, 0.0), 0.05)
        last = -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0 and signals.loudness is not None:      # None until the music has reached the speakers
            signals.other_level = float(self._value[last])


class OtherLevelAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `other_level` slot (M37)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._other_level = OtherLevel(self.ingestion, self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._other_level.update(current_time, dt, self.signals)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_other_level"):                   # the base class resets once before this one is built
            self._other_level.reset()
