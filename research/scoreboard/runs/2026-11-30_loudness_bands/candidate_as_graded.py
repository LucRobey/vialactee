"""
research/experiments/models/BandLoudnessAudioAnalyzer.py - Candidate of the music lab: the `loudness` slot.

Run research/scoreboard/runs/2026-11-30_loudness_bands (work list line M03). The main analyzer, unchanged, which in
addition writes `signals.loudness` itself (`claimed_slots`), in place of the copy of `asserved_total_power`, a level
that follows its own automatic gain. The older levels are not touched.

    loudness   0.0 (-50 dB or less) to 1.0 (-5 dB or more), None until the first audio reaches the speakers

How:
- on every tick, from the bands of the audio front end: the power of a band is its value squared times the number
  of spectrum bins it covers (as in music/BrightnessSignal.py); their sum, in dB, is the level of the whole mix;
- the bands are mean magnitudes, which reads under the true power; BAND_BIAS_DB puts it back (median over the ten
  open tracks, level_bias.py in the run folder). It moves the scale, not the shape of the curve;
- a FIXED scale in dB below full scale (no automatic gain, so a quiet passage and a quiet song read quiet);
- speaker time: measured when the audio arrives, look-ahead seconds before the speakers play it, and written when
  the speakers reach it.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in the update.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

LOW_DB: float = -50.0            # loudness 0: the level under which the truth calls the music silent
HIGH_DB: float = -5.0            # loudness 1: a little above the loudest passages of the open tracks (about -9 dB)
BAND_BIAS_DB: float = -3.3       # level read from the bands minus the true level, median on the open tracks


class BandLoudness:
    """Measures the level of the mix at arrival time; writes it to the record at speaker time."""

    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.lookahead_seconds: float = float(lookahead_seconds)
        matrix = getattr(ingestion, 'multiband_weight_matrix', None)
        self.available: bool = matrix is not None
        if matrix is None:
            return

        # each row of the matrix is a triangle of peak 1 divided by its sum, so 1 / peak is the bins it covers
        self._bins: np.ndarray = 1.0 / np.maximum(matrix.max(axis=1), 1e-12)
        self._power: np.ndarray = np.zeros(matrix.shape[0], dtype=np.float64)
        # the band values back to the mean square of the signal
        scale = 150.0 / (ingestion.buffer_size / 1024.0)
        window = float(np.sum(ingestion.hanning_window ** 2))
        self._to_mean_square: float = 2.0 / (ingestion.buffer_size * window * scale ** 2)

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
        self._said = None                   # what the speakers are playing now; None until the audio reached them

    def update(self, now: float, dt: float, signals: Any) -> None:
        """One tick: measure the audio that has just arrived, then write what the speakers are playing now."""
        if not self.available:
            return
        self._push(now, self._measure())
        self._advance(now, dt)
        signals.loudness = self._said

    def _measure(self) -> float:
        """Level 0..1 of the audio that has just arrived."""
        power = self._power
        np.square(self.ingestion.multiband_fft_values, out=power)
        mean_square = float(power.dot(self._bins)) * self._to_mean_square
        if not mean_square > 1e-12:                                 # digital silence, also catches NaN
            return 0.0
        db = 10.0 * math.log10(mean_square) - BAND_BIAS_DB
        return max(0.0, min(1.0, (db - LOW_DB) / (HIGH_DB - LOW_DB)))

    def _push(self, now: float, value: float) -> None:
        w = self._write
        self._time[w] = now
        self._value[w] = value
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:                                                       # full: forget the oldest
            self._read = (self._read + 1) % self._cap

    def _advance(self, now: float, dt: float) -> None:
        """Take the entry closest to look-ahead seconds old, if one has come due; otherwise keep the last value."""
        due = self.lookahead_seconds - 0.5 * min(max(dt, 0.0), 0.05)
        last = -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0:
            self._said = float(self._value[last])


class BandLoudnessAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The main analyzer plus its own `loudness` slot, measured in dB from the bands."""

    claimed_slots: tuple = ("loudness",)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._loudness = BandLoudness(self.ingestion, self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._loudness.update(current_time, dt, self.signals)

    def reset(self) -> None:
        super().reset()
        self._loudness.reset()
        self.signals.loudness = None
