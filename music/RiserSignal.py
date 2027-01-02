"""
music/RiserSignal.py - The truth-mirrored signal `riser`: the sound keeps getting brighter for several seconds.

Promoted from the music lab on 2026-12-28 with the owner's approval (research/scoreboard/runs/2026-12-28_riser_climb/PROPOSAL.md).
Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by every model built on it, which call `update()` once per tick.

    riser   True / False, None until the first audio has reached the speakers

How: B_b is the front end's value of band b, o_b the log2 of its centre frequency, over the bands from LOW_HZ to HIGH_HZ,

    x = sum B_b o_b / sum B_b, smoothed over SMOOTH_S            octaves, one point every STEP_S
    line through the points of the last WINDOW_S: rise = slope * WINDOW_S, steady = share of the variance it explains
    riser = rise > RISE_OCT and steady > STEADY

- on the ten check songs it finds 13 of the 18 clear climbs, with 4 false alarms in 48 minutes; most of its other answers fall where
  the measurements of the truth disagree, and nobody has checked by ear;
- with live sound it comes 3.5 s after the climb starts: only long climbs leave time to follow it. While there is a look-ahead the
  answer is released LAG_S earlier. A sung phrase that opens can pass for a riser.

Real-time (AXIOM-02): fixed-size arrays created in __init__, filled in place.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.BandKickSignals import band_centres_hz

LOW_HZ, HIGH_HZ = 300.0, 16000.0
SMOOTH_S: float = 0.3
STEP_S: float = 0.05
WINDOW_S: float = 3.5
RISE_OCT: float = 0.4
STEADY: float = 0.75
LAG_S: float = 3.5
POINTS: int = int(round(WINDOW_S / STEP_S))


class RiserSignal:
    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.available = hasattr(ingestion, "multiband_fft_values")
        centres = band_centres_hz(len(ingestion.multiband_fft_values) if self.available else 32)
        self._first, self._last = int(np.searchsorted(centres, LOW_HZ)), int(np.searchsorted(centres, HIGH_HZ))
        self._octave = np.log2(centres[self._first:self._last])
        self.wait = max(0.0, float(lookahead_seconds) - LAG_S)
        self._cap = int(self.wait * 60 * 1.5) + 16
        self._time, self._on = np.zeros(self._cap), np.zeros(self._cap, dtype=bool)
        self._x, self._line, self._v = np.zeros(2 * POINTS), np.arange(POINTS) - (POINTS - 1) / 2.0, np.zeros(POINTS)
        self._square = float((self._line ** 2).sum())
        self.reset()

    def reset(self) -> None:
        self._w = self._r = self._n = 0
        self._sum = self._weight = 0.0                                # of the ticks since the last point
        self._age, self._level = 0.0, None
        self.on, self.rise, self.steady = False, 0.0, 0.0

    def _point(self, dt: float) -> None:
        if self._weight > 0.0:
            middle = self._sum / self._weight
            self._level = middle if self._level is None else self._level + (1.0 - math.exp(-dt / SMOOTH_S)) * (middle - self._level)
        self._sum = self._weight = 0.0
        if self._level is None:
            return
        i = self._n % POINTS                                          # written twice, so the last POINTS are always one slice
        self._x[i] = self._x[i + POINTS] = self._level
        self._n += 1
        if self._n < POINTS:
            return
        v = self._v
        np.subtract(self._x[i + 1:i + 1 + POINTS], self._x[i + 1:i + 1 + POINTS].mean(), out=v)
        slope = float(v.dot(self._line)) / self._square
        self.rise, self.steady = slope * POINTS, slope * slope * self._square / (float(v.dot(v)) + 1e-9)
        self.on = self.rise > RISE_OCT and self.steady > STEADY

    def update(self, now: float, dt: float, signals: Any) -> None:
        if not self.available:
            return
        bands, dt = self.ingestion.multiband_fft_values[self._first:self._last], min(max(dt, 0.0), 0.1)
        self._sum += float(bands.dot(self._octave))
        self._weight += float(bands.sum())
        self._age += dt
        if self._age >= STEP_S - 0.004:
            self._point(self._age)
            self._age = 0.0
        cap, w = self._cap, self._w
        self._time[w % cap], self._on[w % cap] = now, self.on
        self._w = w + 1
        self._r, last = max(self._r, self._w - cap), -1
        while self._r < self._w and now - self._time[self._r % cap] >= self.wait - 0.5 * min(dt, 0.05):
            last = self._r % cap
            self._r += 1
        if last >= 0 and signals is not None and signals.loudness is not None:
            signals.riser = bool(self._on[last])
