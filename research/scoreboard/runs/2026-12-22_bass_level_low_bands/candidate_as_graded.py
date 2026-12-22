"""Candidate of run 2026-12-22_bass_level_low_bands (work list M36): the level of the bass line.

A bass note is held, a kick dies away. X_k is frequency k of the front end's 4096 samples (k = 5..15, 54 to 162 Hz):

    P_k   = 2 / (N * sum hann^2) * |X_k|^2                       (sum = 1 at full scale)
    held  = sum over k of  min( P_k over the last HOLD_TICKS ticks )      a short thump is gone, a note stays
    dB    = 10 log10(held),  not under LOW_DB, smoothed with a time constant SMOOTH_S
    bass_level = clip((dB - LOW_DB) / (HIGH_DB - LOW_DB), 0, 1)           fixed scale, no automatic gain

The smallest value and the smoothing make it late by about LAG_S; while there is a look-ahead the slot is released that much
earlier, so the lights are on time. Without look-ahead it would simply be that late. Nothing else uses the future.
The frequencies are computed here, by wrapping process_raw_audio on this instance; at promotion they are read from the
spectrum music/AudioIngestion.py already has.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

FIRST_BIN: int = 5
LAST_BIN: int = 15
HOLD_TICKS: int = 4
SMOOTH_S: float = 0.05
LAG_S: float = 0.07
LOW_DB: float = -55.0
HIGH_DB: float = -10.0


class BassLevel:
    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        n = int(ingestion.buffer_size)
        bins = np.arange(FIRST_BIN, LAST_BIN + 1)
        angle = 2.0 * np.pi * bins[:, None] * np.arange(n)[None, :] / n
        window = ingestion.hanning_window
        scale = math.sqrt(2.0 / (n * float(np.sum(window ** 2))))
        self._waves: np.ndarray = np.concatenate((np.cos(angle), np.sin(angle))) * window * scale
        self._x: np.ndarray = np.zeros(n)
        self._parts: np.ndarray = np.zeros(2 * len(bins))
        self._cos, self._sin = self._parts[: len(bins)], self._parts[len(bins):]
        self._power: np.ndarray = np.zeros((HOLD_TICKS, len(bins)))
        self._least: np.ndarray = np.zeros(len(bins))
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
        self._power.fill(0.0)
        self._db = LOW_DB
        self._tick = self._write = self._read = self._count = 0

    def hear(self, audio: Any) -> None:
        """Power of the eleven frequencies in the audio that has just arrived."""
        if len(audio) != len(self._x):
            return
        self._x[:] = audio
        np.dot(self._waves, self._x, out=self._parts)
        np.square(self._parts, out=self._parts)
        np.add(self._cos, self._sin, out=self._power[self._tick % HOLD_TICKS])
        self._tick += 1

    def _level(self, dt: float) -> float:
        np.minimum.reduce(self._power, axis=0, out=self._least)
        held = float(self._least.sum())
        db = max(LOW_DB, 10.0 * math.log10(held)) if held > 1e-12 else LOW_DB        # also catches NaN
        self._db += (1.0 - math.exp(-max(dt, 0.0) / SMOOTH_S)) * (db - self._db)
        return max(0.0, min(1.0, (self._db - LOW_DB) / (HIGH_DB - LOW_DB)))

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
            signals.bass_level = float(self._value[last])


class BassLevelAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `bass_level` slot (M36)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._bass_level = BassLevel(self.ingestion, self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._bass_level.update(current_time, dt, self.signals)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_bass_level"):                    # the base class resets once before this one is built
            self._bass_level.reset()
