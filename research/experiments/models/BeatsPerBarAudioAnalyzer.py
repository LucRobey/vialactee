"""
research/experiments/models/BeatsPerBarAudioAnalyzer.py - Candidate of the music lab: are there three or four beats in a bar?

Run research/scoreboard/runs/2026-12-28_beats_per_bar_three (work list M46). Fills `beats_per_bar` with 4 or 3, None until the first beat.
For each beat of the analyser, music/BarPositionSignal.py measures five accents: low, mid and high onset, change of the spectrum, change
of the notes. They are read BACK beats later, when the sound after the beat has been heard, so nothing needs a look-ahead.

    z_j(n)  accent j of beat n: minus its running mean, over its running spread, kept within +-LIMIT
    C_k     sum over j of z_j(n) z_j(n - k), fading over MEMORY beats;   E = the same with k = 0
    three   = (C_3 + C_6 / 2 - C_4 - C_8 / 2) / E
    3 when three > ON, 4 when three < OFF, unchanged in between; 4 before FIRST beats and after a stop of STOP_S
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.BarPositionSignal import BarPositionSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

MEMORY = 48.0
Z_MEMORY = 64.0
LIMIT = 2.5
ON, OFF = 0.20, -0.05
FIRST = 24
STOP_S = 2.5
BACK = 2
LAGS = ((3, 1.0), (6, 0.5), (4, -1.0), (8, -0.5))


class Meter:
    """Two values a beat: feed `beat` with the five accents (the last one negative when unknown)."""

    def __init__(self) -> None:
        self._mean, self._var, self._z, self._d = np.zeros(5), np.ones(5), np.zeros(5), np.zeros(5)
        self._past = np.zeros((8, 5))
        self.reset()

    def reset(self) -> None:
        self._mean.fill(0.0)
        self._var.fill(1.0)
        self._seen = [0] * 5
        self.new_song()

    def new_song(self) -> None:
        self._past.fill(0.0)
        self._sum, self._energy, self._n = 0.0, 0.0, 0
        self.three, self.beats = 0.0, 4

    def beat(self, accents: Any) -> None:
        z = self._z
        for j in range(5):
            x = float(accents[j])
            z[j] = 0.0
            if (j == 4 and x < 0.0) or not math.isfinite(x):
                continue
            self._seen[j] += 1
            a = max(1.0 / Z_MEMORY, 1.0 / self._seen[j])
            d = x - self._mean[j]
            self._mean[j] += a * d
            self._var[j] = (1.0 - a) * (self._var[j] + a * d * d)
            if self._seen[j] > 3:
                z[j] = min(LIMIT, max(-LIMIT, (x - self._mean[j]) / (math.sqrt(self._var[j]) + 1e-6)))
        keep, new = 1.0 - 1.0 / MEMORY, 0.0
        for lag, weight in LAGS:
            new += weight * float(z.dot(self._past[(self._n - lag) % 8]))
        self._sum = keep * self._sum + new
        self._energy = keep * self._energy + float(z.dot(z))
        self._past[self._n % 8] = z
        self._n += 1
        self.three = self._sum / (self._energy + 1e-9) if self._n >= FIRST else 0.0
        self.beats = 3 if self.three > (OFF if self.beats == 3 else ON) else 4


class _BarPosition(BarPositionSignal):
    """The installed count, which also hands over the accents of each beat."""

    def __init__(self, lookahead_seconds: float) -> None:
        self.meter = Meter()
        self._entries = [-1] * (BACK + 1)
        self._heard = None
        super().__init__(lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        self.meter.reset()
        self._entries[:] = [-1] * (BACK + 1)
        self._heard = None

    def _beat(self, now: float, ahead_s: float) -> None:
        super()._beat(now, ahead_s)
        if self._heard is not None and now - self._heard > STOP_S:
            self.meter.new_song()
            self._entries[:] = [-1] * (BACK + 1)
        self._heard = now
        self._entries.append(self._speaker_entry(now) + int(round(ahead_s * 60.0)))
        self._entries.pop(0)
        a = self._entries[0]                                          # the beat BACK beats ago
        m = min(self._ngaps, 8)
        h = int(min(60.0, max(12.0, float(np.median(self._gaps[:m])) if m else 30.0)))
        if a >= 0 and self._features(a, h):
            self.meter.beat((self._feat[0], self._feat[1], self._feat[2], self._feat[3], self._notes))


class BeatsPerBarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus `beats_per_bar`."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._bar_position = _BarPosition(self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        if self.signals is not None and self.signals.bar_position:
            self.signals.beats_per_bar = self._bar_position.meter.beats
