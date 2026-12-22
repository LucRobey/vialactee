"""Candidate of run 2026-12-22_drums_level_rises (work list M33): how loud the drums are, without separating them.

A drum hit makes the bands jump within a few hundredths of a second; a voice or a held note does so much less. P_b is the
power of band b (1 to 32, low to high) on this tick:

    rise  = sum over b of  b^-0.5 * max(0, P_b(now) - P_b(2 ticks ago))
    v     = max( 10 log10(rise + 1),  v - FALL_DB_S * dt )
    drums_level   = clip( (v - LOW_DB) / (HIGH_DB - LOW_DB), 0, 1 )
    drums_present = mean of drums_level over the last PRESENT_S  >  PRESENT_OVER

Measured when the audio arrives, written when the speakers play it. It uses nothing of the future.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

TILT: float = -0.5          # low bands count more
FALL_DB_S: float = 55.0     # how fast the level falls after a hit
LOW_DB: float = 50.0        # drums_level 0, in dB of the front end's band values (not of full scale)
HIGH_DB: float = 75.0       # drums_level 1
PRESENT_S: float = 2.0
PRESENT_OVER: float = 0.35


class DrumsLevel:
    def __init__(self, nb_bands: int, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        self._weight: np.ndarray = np.arange(1.0, nb_bands + 1.0) ** TILT
        self._power = [np.zeros(nb_bands), np.zeros(nb_bands), np.zeros(nb_bands)]      # now, 1 and 2 ticks ago
        self._jump: np.ndarray = np.zeros(nb_bands)
        self._cap: int = max(16, int(self.lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap)
        self._value: np.ndarray = np.zeros((self._cap, 2))
        self._recent: np.ndarray = np.zeros(int(PRESENT_S * 60))
        self.reset()

    def reset(self) -> None:
        for p in self._power:
            p.fill(0.0)
        self._recent.fill(0.0)
        self._sum = self._v = 0.0
        self._ticks = self._write = self._read = self._count = 0

    def update(self, now: float, dt: float, bands: Any, signals: Any) -> None:
        old = self._power.pop()
        self._power.insert(0, old)
        np.square(bands, out=old)
        level = 0.0
        if self._ticks >= 2:
            np.subtract(old, self._power[2], out=self._jump)
            np.maximum(self._jump, 0.0, out=self._jump)
            rise = float(self._jump.dot(self._weight))
            self._v = max(10.0 * math.log10(rise + 1.0), self._v - FALL_DB_S * dt)
            level = max(0.0, min(1.0, (self._v - LOW_DB) / (HIGH_DB - LOW_DB)))
        n = len(self._recent)
        i = self._ticks % n
        self._sum += level - self._recent[i]
        self._recent[i] = level
        self._ticks += 1
        present = self._sum / min(n, self._ticks) > PRESENT_OVER

        w = self._write
        self._time[w], self._value[w, 0], self._value[w, 1] = now, level, present
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:
            self._read = (self._read + 1) % self._cap
        due = self.lookahead_seconds - 0.5 * min(max(dt, 0.0), 0.05)
        last = -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0:
            signals.drums_level = float(self._value[last, 0])
            signals.drums_present = bool(self._value[last, 1] > 0.5)


class DrumsLevelAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus `drums_level` and `drums_present` (M33)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._drums = DrumsLevel(len(self.ingestion.multiband_fft_values), self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._drums.update(current_time, dt, self.ingestion.multiband_fft_values, self.signals)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_drums"):
            self._drums.reset()
