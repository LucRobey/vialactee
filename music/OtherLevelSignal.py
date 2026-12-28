"""
music/OtherLevelSignal.py - The truth-mirrored signal `other_level`: how loud are the instruments that are neither
drums nor bass (guitars, keyboards, synths), the voice left out?

Promoted from the music lab on 2026-12-23 with the owner's approval
(research/scoreboard/runs/2026-12-22_voice_timbre/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main analyzer)
and by every model built on it, which call `update()` once per tick after LoudnessSignal.

    other_level   0.0 (30 dB or less) to 1.0 (65 dB or more), None until the first audio has reached the speakers

How: a held note stays, a drum dies away, and a sung word keeps changing the shape of the spectrum. B_b is the front
end's value of band b (32 bands).

    c_k = sqrt(2/32) * sum over b of ln(B_b + 1) * cos(pi * k * (2b - 1) / 64),  k = 1..12     shape, without the loudness
    s_k = c_k averaged over SHAPE_S;   m_k = standard deviation of c_k over MOVE_S             the shape, how much it moves
    gap = BIAS_DB + sum of WEIGHTS_SHAPE_k * s_k + sum of WEIGHTS_MOVE_k * m_k                 dB: voice above the instruments
    L   = 10 log10(1 + sum over bands 3..12 of the smallest B_b^2 of the last HOLD_TICKS), smoothed over SMOOTH_S
    other_level = clip((L - 10 log10(1 + 10^(gap / 20)) - LOW_DB) / (HIGH_DB - LOW_DB), 0, 1)  fixed scale, no automatic gain

- the 24 weights are a fit on the ten open songs (runs/2026-12-22_voice_timbre/fit.py); a voice can still be heard as an
  instrument, and a synth that keeps moving as a voice;
- it is late by about LAG_S. While there is a look-ahead the value is released that much earlier, so it is on time;
  without look-ahead it is that late. Nothing else uses the future.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

SHAPE_S: float = 0.1
MOVE_S: float = 0.5
WEIGHTS_SHAPE = (-0.369, -1.298, -2.02, -3.268, 3.295, -0.429, -0.715, 3.124, 3.022, -0.895, 0.877, 0.251)
WEIGHTS_MOVE = (-6.144, 2.739, 6.695, 9.138, 7.483, -0.441, 5.388, 14.155, 5.8, 7.445, 8.392, 14.639)
BIAS_DB: float = -32.85
FIRST_BAND, LAST_BAND = 3, 12               # counted from 1
HOLD_TICKS: int = 9
SMOOTH_S: float = 0.05
LAG_S: float = 0.12
LOW_DB: float = 30.0
HIGH_DB: float = 65.0


class OtherLevelSignal:
    """Reads the held middle bands at arrival time; writes their level, without the voice, at speaker time."""

    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.wait: float = max(0.0, float(lookahead_seconds) - LAG_S)
        self.available: bool = hasattr(ingestion, "multiband_fft_values")
        n, k = (len(ingestion.multiband_fft_values) if self.available else 32), np.arange(1, 13)
        self._cos: np.ndarray = math.sqrt(2.0 / n) * np.cos(np.pi * k[:, None] * (2 * np.arange(n)[None, :] + 1) / (2 * n))
        self._w_shape, self._w_move = np.array(WEIGHTS_SHAPE), np.array(WEIGHTS_MOVE)
        self._log: np.ndarray = np.zeros(n)
        self._c, self._step, self._shape, self._mean, self._square, self._move = (np.zeros(12) for _ in range(6))
        self._bands = slice(FIRST_BAND - 1, LAST_BAND)
        self._power: np.ndarray = np.zeros((HOLD_TICKS, LAST_BAND - FIRST_BAND + 1))
        self._least: np.ndarray = np.zeros(LAST_BAND - FIRST_BAND + 1)
        self._cap: int = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap)
        self._value: np.ndarray = np.zeros(self._cap)
        self.reset()

    def reset(self) -> None:
        for a in (self._shape, self._mean, self._square, self._power):
            a.fill(0.0)
        self._db: float = 0.0
        self.gap_db: float = 0.0
        self.heard: float = 0.0
        self._tick = self._write = self._read = self._count = 0

    def _average(self, into: np.ndarray, x: np.ndarray, share: float) -> None:
        np.subtract(x, into, out=self._step)
        self._step *= share
        into += self._step

    def _voice_gap(self, dt: float) -> float:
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

    def _level(self, dt: float) -> float:
        self.gap_db = self._voice_gap(dt)
        np.square(self.ingestion.multiband_fft_values[self._bands], out=self._power[self._tick])
        self._tick = (self._tick + 1) % HOLD_TICKS
        np.minimum.reduce(self._power, axis=0, out=self._least)
        held = float(self._least.sum())
        db = 10.0 * math.log10(held + 1.0) if held > 0.0 else 0.0                    # also catches NaN
        self._db += (1.0 - math.exp(-dt / SMOOTH_S)) * (db - self._db)
        voice = 10.0 * math.log10(1.0 + 10.0 ** (0.5 * self.gap_db / 10.0))
        return max(0.0, min(1.0, (self._db - voice - LOW_DB) / (HIGH_DB - LOW_DB)))

    def update(self, now: float, dt: float, signals: Any) -> None:
        """One tick: note the audio that has just arrived, then write what the speakers are playing now."""
        if not self.available:
            return
        w = self._write
        self.heard = self._level(max(dt, 0.0))                       # read by music/LayersSignal.py
        self._time[w], self._value[w] = now, self.heard
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:                                                       # full: forget the oldest
            self._read = (self._read + 1) % self._cap

        due, last = self.wait - 0.5 * min(max(dt, 0.0), 0.05), -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0 and signals.loudness is not None:              # None until the music has reached the speakers
            signals.other_level = float(self._value[last])
