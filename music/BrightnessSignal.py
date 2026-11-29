"""
music/BrightnessSignal.py - The truth-mirrored signal `brightness`: is the sound dark or bright right now?

Promoted from the music lab on 2026-11-29 with the owner's approval
(research/scoreboard/runs/2026-11-29_brightness_bands/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main
analyzer) and by every model built on it, which call `update()` once per tick; nothing the analyzer already computes
is changed. Until then the slot was a copy of `context.vertical_center`, which that property still gives.

    brightness   0.0 (dark) to 1.0 (bright), None while there is no sound

How (the same measure as the truth, research/truth/measures.py `centroid_oct`):
- on every tick, from the bands of the audio front end: the power of a band is its value squared times the number
  of spectrum bins it covers, and its place is the logarithm of its centre frequency; the brightness is the centre
  of mass of those places, in octaves, up to TOP_HZ;
- it goes on a FIXED scale (no automatic gain, so a dark song reads dark): 0 at SCALE_LOW_HZ or under, 1 at
  SCALE_HIGH_HZ or over, 0.2 per octave;
- speaker time: it is measured when the audio arrives, look-ahead seconds before the speakers play it, and written
  to its slot when the speakers reach it;
- the slot is None until the first audio has reached the speakers, while there is no sound to measure (under
  SILENT_DB, as in the truth), and with a front end that has no multi-band filterbank.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.BandKickSignals import band_centres_hz

TOP_HZ: float = 16000.0          # bands centred above this are left out, as in the truth
SCALE_LOW_HZ: float = 100.0      # brightness 0
SCALE_HIGH_HZ: float = 3200.0    # brightness 1 (five octaves above)
SILENT_DB: float = -70.0         # under this there is no sound to measure
NO_SOUND: float = -1.0           # delay line mark for a tick without sound


class BrightnessSignal:
    """Measures the brightness at arrival time; writes it to the record at speaker time."""

    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.lookahead_seconds: float = float(lookahead_seconds)
        matrix = getattr(ingestion, 'multiband_weight_matrix', None)
        self.available: bool = matrix is not None
        if matrix is None:
            return

        centres = band_centres_hz(matrix.shape[0])
        # each row of the matrix is a triangle of peak 1 divided by its sum, so 1 / peak is the bins it covers
        bins = 1.0 / np.maximum(matrix.max(axis=1), 1e-12)
        self._weight: np.ndarray = np.where(centres <= TOP_HZ, bins, 0.0)
        self._octave: np.ndarray = np.log2(centres)
        self._power: np.ndarray = np.zeros(len(centres), dtype=np.float64)
        # the band values back to the mean square of the signal, to know when there is no sound
        scale = 150.0 / (ingestion.buffer_size / 1024.0)
        window = float(np.sum(ingestion.hanning_window ** 2))
        to_mean_square = 2.0 / (ingestion.buffer_size * window * scale ** 2)
        self._silent_power: float = 10.0 ** (SILENT_DB / 10.0) / to_mean_square
        self._low: float = math.log2(SCALE_LOW_HZ)
        self._span: float = math.log2(SCALE_HIGH_HZ) - self._low

        self._cap: int = max(16, int(self.lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap, dtype=np.float64)
        self._value: np.ndarray = np.zeros(self._cap, dtype=np.float64)
        self.reset()

    def reset(self) -> None:
        if not self.available:
            return
        self._time.fill(0.0)
        self._value.fill(0.0)
        self._write = self._read = self._count = 0

    def update(self, now: float, dt: float, signals: Any) -> None:
        """One tick: measure the audio that has just arrived, then write what the speakers are playing now."""
        if not self.available:
            return
        self._push(now, self._measure())
        self._write_slot(now, dt, signals)

    def _measure(self) -> float:
        """Brightness 0..1 of the audio that has just arrived, or NO_SOUND."""
        power = self._power
        np.square(self.ingestion.multiband_fft_values, out=power)
        np.multiply(power, self._weight, out=power)
        total = float(power.sum())
        if not total > self._silent_power:                          # also catches NaN
            return NO_SOUND
        centre = float(power.dot(self._octave)) / total
        return max(0.0, min(1.0, (centre - self._low) / self._span))

    def _push(self, now: float, value: float) -> None:
        w = self._write
        self._time[w] = now
        self._value[w] = value
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:                                                       # full: forget the oldest
            self._read = (self._read + 1) % self._cap

    def _write_slot(self, now: float, dt: float, signals: Any) -> None:
        """Write what the speakers are playing now: the entry closest to look-ahead seconds old."""
        due = self.lookahead_seconds - 0.5 * min(max(dt, 0.0), 0.05)
        last = -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0:                                               # otherwise the slot keeps what it says
            value = float(self._value[last])
            signals.brightness = None if value == NO_SOUND else value
