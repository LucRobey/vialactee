"""Candidate of run 2026-12-22_band_sub_level (work list M32): the level of the deepest sounds, 20 to 60 Hz.

The front end's lowest band runs from 20 to about 185 Hz, so nothing says how much of the low end is really deep. The
front end's 4096 samples hold four frequencies in the range (21.5, 32.3, 43.1 and 53.8 Hz); their energy is the level:

    X_k  = sum over the window of audio * hann * exp(-2 i pi k n / N),   k = 2..5
    dB   = 10 log10( 2 / (N * sum hann^2) * sum |X_k|^2 )                (0 dB = full scale)
    band_sub = clip((dB - LOW_DB) / (HIGH_DB - LOW_DB), 0, 1)            fixed scale, no automatic gain

It is measured when the audio arrives and written when the speakers play it. The four frequencies are computed here, by
wrapping process_raw_audio on this instance; at promotion they are read from the spectrum music/AudioIngestion.py already has.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

LO_HZ: float = 20.0
HI_HZ: float = 60.0
LOW_DB: float = -60.0       # band_sub 0: a deep sound this quiet is not heard under the music
HIGH_DB: float = -10.0      # band_sub 1: a little above the deepest passages of the open songs (about -12 dB)


class SubLevel:
    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        n = int(ingestion.buffer_size)
        freqs = np.fft.rfftfreq(n, 1.0 / ingestion.sample_rate)
        bins = np.where((freqs >= LO_HZ) & (freqs < HI_HZ))[0]
        angle = 2.0 * np.pi * bins[:, None] * np.arange(n)[None, :] / n
        window = ingestion.hanning_window
        self._waves: np.ndarray = np.concatenate((np.cos(angle), np.sin(angle))) * window
        self._to_mean_square: float = 2.0 / (n * float(np.sum(window ** 2)))
        self._x: np.ndarray = np.zeros(n)
        self._parts: np.ndarray = np.zeros(2 * len(bins))
        self._cap: int = max(16, int(self.lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap)
        self._value: np.ndarray = np.zeros(self._cap)
        self.reset()

        original = ingestion.process_raw_audio

        def heard(audio: Any) -> None:
            original(audio)
            self.hear(audio)
        ingestion.process_raw_audio = heard

    def reset(self) -> None:
        self._level = 0.0
        self._write = self._read = self._count = 0

    def hear(self, audio: Any) -> None:
        """Level 0..1 of the audio that has just arrived."""
        if len(audio) != len(self._x):
            return
        self._x[:] = audio
        np.dot(self._waves, self._x, out=self._parts)
        mean_square = float(self._parts.dot(self._parts)) * self._to_mean_square
        if not mean_square > 1e-12:                         # digital silence, also catches NaN
            self._level = 0.0
            return
        db = 10.0 * math.log10(mean_square)
        self._level = max(0.0, min(1.0, (db - LOW_DB) / (HIGH_DB - LOW_DB)))

    def update(self, now: float, dt: float, signals: Any) -> None:
        w = self._write
        self._time[w], self._value[w] = now, self._level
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
        if last >= 0:                                       # otherwise the slot keeps what it says
            signals.band_sub = float(self._value[last])


class SubLevelAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `band_sub` slot (M32)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._sub_level = SubLevel(self.ingestion, self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._sub_level.update(current_time, dt, self.signals)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_sub_level"):                     # the base class resets once before this one is built
            self._sub_level.reset()
