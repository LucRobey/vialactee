"""Candidate of run 2026-12-22_voice_timbre (work list M38, M37): the level of the voice, and of the other instruments without it.

A sung word keeps changing the shape of the spectrum (vowels, consonants); a held chord does not. B_b is the front end's value of band b (32 bands).

    c_k   = sqrt(2/32) * sum over b of ln(B_b + 1) * cos(pi * k * (2b - 1) / 64),   k = 1..12      the shape, without the loudness
    s_k   = c_k averaged over SHAPE_S;    m_k = standard deviation of c_k over MOVE_S               the shape, and how much it moves
    gap   = BIAS_DB + sum of WEIGHTS_SHAPE_k * s_k + sum of WEIGHTS_MOVE_k * m_k                     dB: voice above (+) or below (-) the instruments
    L     = 10 log10(1 + sum over bands of the smallest power of the last ticks), smoothed over SMOOTH_S
    voice  = L(bands 3..16, 4 ticks) - 10 log10(1 + 10^(-gap / 10))
    others = L(bands 3..12, 9 ticks) - 10 log10(1 + 10^(+gap / 20))                                 half as sharp: safer for the instruments
    vocal_level = clip((voice - 25) / 37, 0, 1)        other_level = clip((others - 30) / 35, 0, 1)

The weights are fitted on the ten open songs (runs/2026-12-22_voice_timbre/fit.py). Each value is released early by its own lateness, as long as
there is a look-ahead; nothing else uses the future.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

SHAPE_S: float = 0.1
MOVE_S: float = 0.5
SMOOTH_S: float = 0.05
WEIGHTS_SHAPE = (-0.369, -1.298, -2.02, -3.268, 3.295, -0.429, -0.715, 3.124, 3.022, -0.895, 0.877, 0.251)
WEIGHTS_MOVE = (-6.144, 2.739, 6.695, 9.138, 7.483, -0.441, 5.388, 14.155, 5.8, 7.445, 8.392, 14.639)
BIAS_DB: float = -32.85
#             first band, last band (from 1), hold ticks, sharpness (+ voice, - others), dB for 0, dB for 1, lateness s
VOICE = (3, 16, 4, 1.0, 25.0, 62.0, 0.06)
OTHERS = (3, 12, 9, -0.5, 30.0, 65.0, 0.12)


class _HeldLevel:
    """The held level of some bands, its share for one family, and the wait until the speakers play it."""

    def __init__(self, spec: tuple, lookahead_seconds: float) -> None:
        first, last, hold, self.sharp, self.low, self.high, lag = spec
        self.bands = slice(first - 1, last)
        self.wait: float = max(0.0, lookahead_seconds - lag)
        self._power: np.ndarray = np.zeros((hold, last - first + 1))
        self._least: np.ndarray = np.zeros(last - first + 1)
        self._cap: int = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap)
        self._value: np.ndarray = np.zeros(self._cap)
        self.reset()

    def reset(self) -> None:
        self._power.fill(0.0)
        self._db = 0.0
        self._tick = self._write = self._read = self._count = 0

    def update(self, bands: np.ndarray, gap: float, now: float, dt: float) -> float:
        """Notes this tick's value; returns the one the speakers are playing, -1 if there is none yet."""
        np.square(bands[self.bands], out=self._power[self._tick])
        self._tick = (self._tick + 1) % len(self._power)
        np.minimum.reduce(self._power, axis=0, out=self._least)
        held = float(self._least.sum())
        db = 10.0 * math.log10(held + 1.0) if held > 0.0 else 0.0               # also catches NaN
        self._db += (1.0 - math.exp(-max(dt, 0.0) / SMOOTH_S)) * (db - self._db)
        share = 10.0 * math.log10(1.0 + 10.0 ** (-self.sharp * gap / 10.0))
        w = self._write
        self._time[w], self._value[w] = now, max(0.0, min(1.0, (self._db - share - self.low) / (self.high - self.low)))
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:
            self._read = (self._read + 1) % self._cap
        due, last = self.wait - 0.5 * min(max(dt, 0.0), 0.05), -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        return float(self._value[last]) if last >= 0 else -1.0


class VoiceTimbre:
    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        n, k = len(ingestion.multiband_fft_values), np.arange(1, 13)
        self._cos: np.ndarray = math.sqrt(2.0 / n) * np.cos(np.pi * k[:, None] * (2 * np.arange(n)[None, :] + 1) / (2 * n))
        self._w_shape, self._w_move = np.array(WEIGHTS_SHAPE), np.array(WEIGHTS_MOVE)
        self._log: np.ndarray = np.zeros(n)
        self._c, self._step, self._shape, self._mean, self._square, self._move = (np.zeros(12) for _ in range(6))
        self._voice, self._others = _HeldLevel(VOICE, lookahead_seconds), _HeldLevel(OTHERS, lookahead_seconds)
        self.gap_db: float = 0.0

    def reset(self) -> None:
        for a in (self._shape, self._mean, self._square):
            a.fill(0.0)
        self._voice.reset()
        self._others.reset()

    def _average(self, into: np.ndarray, x: np.ndarray, share: float) -> None:
        np.subtract(x, into, out=self._step)
        self._step *= share
        into += self._step

    def _gap(self, dt: float) -> float:
        np.log1p(self.ingestion.multiband_fft_values, out=self._log)
        np.dot(self._cos, self._log, out=self._c)
        slow = 1.0 - math.exp(-dt / MOVE_S)
        self._average(self._shape, self._c, 1.0 - math.exp(-dt / SHAPE_S))
        self._average(self._mean, self._c, slow)
        np.square(self._c, out=self._c)
        self._average(self._square, self._c, slow)
        np.square(self._mean, out=self._move)
        np.subtract(self._square, self._move, out=self._move)
        np.maximum(self._move, 0.0, out=self._move)
        np.sqrt(self._move, out=self._move)
        gap = BIAS_DB + float(self._w_shape.dot(self._shape)) + float(self._w_move.dot(self._move))
        return max(-60.0, min(60.0, gap)) if gap == gap else -60.0

    def update(self, now: float, dt: float, signals: Any) -> None:
        self.gap_db = self._gap(max(dt, 0.0))
        bands = self.ingestion.multiband_fft_values
        voice, others = self._voice.update(bands, self.gap_db, now, dt), self._others.update(bands, self.gap_db, now, dt)
        if signals.loudness is None:                        # None until the music has reached the speakers
            return
        if voice >= 0.0:
            signals.vocal_level = voice
        if others >= 0.0:
            signals.other_level = others


class VoiceTimbreAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `vocal_level` and `other_level` slots."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._voice_timbre = VoiceTimbre(self.ingestion, self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._voice_timbre.update(current_time, dt, self.signals)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_voice_timbre"):                  # the base class resets once before this one is built
            self._voice_timbre.reset()
