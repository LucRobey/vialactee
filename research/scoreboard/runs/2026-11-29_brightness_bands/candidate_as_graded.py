"""
research/experiments/models/BandBrightnessAudioAnalyzer.py - Candidate of the music lab: the `brightness` slot.

Run research/scoreboard/runs/2026-11-29_brightness_bands, work list line M02.

Today the slot is copied from `context.vertical_center`, which is not a brightness measure. This candidate writes
what the truth measures (research/truth/measures.py, `centroid_oct`): the centre of mass of the spectrum, in
octaves, each frequency weighted by its power, between 50 Hz and 16 kHz.

How:
- on every tick, from the 32 bands of the audio front end: the power of a band is its value squared times the
  number of spectrum bins it covers, and its place is the logarithm of its centre frequency;
- the centre in octaves goes on a FIXED scale (no automatic gain, so a dark song reads dark): 0 at 100 Hz or
  under, 1 at 3.2 kHz or over, 0.2 per octave;
- speaker time: the value is measured when the audio arrives and written when the speakers reach it;
- the slot is None before the first audio reaches the speakers, and while there is no sound to measure
  (under -70 dB, as in the truth).

Real-time (AXIOM-02): arrays created in __init__, no array created per tick.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional

import numpy as np

from music.BandKickSignals import band_centres_hz
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.RhythmConfig import RhythmConfig

TOP_HZ: float = 16000.0          # bands centred above this are left out, as in the truth
SCALE_LOW_HZ: float = 100.0      # brightness 0
SCALE_HIGH_HZ: float = 3200.0    # brightness 1 (five octaves above)
SILENT_DB: float = -70.0         # under this there is no sound to measure
NO_SOUND: float = -1.0           # delay line mark for a tick without sound


class BandBrightnessAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The main analyzer plus a `brightness` slot measured on the spectrum."""

    claimed_slots = ("brightness",)

    def __init__(self, ingestion: Any = None, infos: Optional[Dict[str, Any]] = None,
                 config: Optional[RhythmConfig] = None) -> None:
        super().__init__(ingestion=ingestion, infos=infos, config=config)
        matrix = self.ingestion.multiband_weight_matrix
        centres = band_centres_hz(matrix.shape[0])
        # each row of the matrix is a triangle of peak 1 divided by its sum, so 1 / peak is the bins it covers
        bins = 1.0 / np.maximum(matrix.max(axis=1), 1e-12)
        self._br_weight: np.ndarray = np.where(centres <= TOP_HZ, bins, 0.0)
        self._br_octave: np.ndarray = np.log2(centres)
        self._br_power: np.ndarray = np.zeros(len(centres), dtype=np.float64)
        # the band values back to the mean square of the signal, to know when there is no sound
        scale = 150.0 / (self.ingestion.buffer_size / 1024.0)
        window = float(np.sum(self.ingestion.hanning_window ** 2))
        to_mean_square = 2.0 / (self.ingestion.buffer_size * window * scale ** 2)
        self._br_silent_power: float = 10.0 ** (SILENT_DB / 10.0) / to_mean_square
        self._br_low: float = math.log2(SCALE_LOW_HZ)
        self._br_span: float = math.log2(SCALE_HIGH_HZ) - self._br_low

        self._br_cap: int = max(16, int(self.lookahead_seconds * 60 * 1.5) + 2)
        self._br_time: np.ndarray = np.zeros(self._br_cap, dtype=np.float64)
        self._br_value: np.ndarray = np.zeros(self._br_cap, dtype=np.float64)
        self._br_write = self._br_read = self._br_count = 0

    def reset(self) -> None:
        super().reset()
        self._br_time.fill(0.0)
        self._br_value.fill(0.0)
        self._br_write = self._br_read = self._br_count = 0

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)      # everything production does, unchanged
        self._push_brightness(current_time, self._measure_brightness())
        self._write_brightness(current_time, dt)

    def _measure_brightness(self) -> float:
        """Brightness 0..1 of the audio that has just arrived, or NO_SOUND."""
        power = self._br_power
        np.square(self.ingestion.multiband_fft_values, out=power)
        np.multiply(power, self._br_weight, out=power)
        total = float(power.sum())
        if not total > self._br_silent_power:                       # also catches NaN
            return NO_SOUND
        centre = float(power.dot(self._br_octave)) / total
        return max(0.0, min(1.0, (centre - self._br_low) / self._br_span))

    def _push_brightness(self, now: float, value: float) -> None:
        w = self._br_write
        self._br_time[w] = now
        self._br_value[w] = value
        self._br_write = (w + 1) % self._br_cap
        if self._br_count < self._br_cap:
            self._br_count += 1
        else:                                                       # full: forget the oldest
            self._br_read = (self._br_read + 1) % self._br_cap

    def _write_brightness(self, now: float, dt: float) -> None:
        """Write what the speakers are playing now: the entry closest to look-ahead seconds old."""
        due = self.lookahead_seconds - 0.5 * min(max(dt, 0.0), 0.05)
        last = -1
        while self._br_count > 0 and now - self._br_time[self._br_read] >= due:
            last = self._br_read
            self._br_read = (last + 1) % self._br_cap
            self._br_count -= 1
        if last >= 0:                                               # otherwise the slot keeps what it says
            value = float(self._br_value[last])
            self.signals.brightness = None if value == NO_SOUND else value
