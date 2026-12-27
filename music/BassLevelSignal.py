"""
music/BassLevelSignal.py - The truth-mirrored signal `bass_level`: how loud is the bass line, most of the kick left out?

Promoted from the music lab on 2026-12-22 with the owner's approval
(research/scoreboard/runs/2026-12-22_bass_level_low_bands/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main
analyzer) and by every model built on it, which call `update()` once per tick after LoudnessSignal.

    bass_level   0.0 (-55 dB or less) to 1.0 (-10 dB or more), None until the first audio has reached the speakers

How: a bass note is held, a kick dies away. music/AudioIngestion.py keeps the power P_k of the eleven frequencies of its
spectrum from 54 to 162 Hz (`bass_powers`, their sum is 1.0 at full scale):

    held = sum over k of  min( P_k over the last HOLD_TICKS ticks )       a short thump is gone, a note stays
    dB   = 10 log10(held), not under LOW_DB, smoothed with a time constant SMOOTH_S
    bass_level = clip((dB - LOW_DB) / (HIGH_DB - LOW_DB), 0, 1)           fixed scale, no automatic gain

- a low guitar or a kick with a long tail can still read as bass;
- the minimum and the smoothing make it late by about LAG_S. While there is a look-ahead the value is released that much
  earlier, so it is on time; without look-ahead it is that late. Nothing else uses the future.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

HOLD_TICKS: int = 4
SMOOTH_S: float = 0.05
LAG_S: float = 0.07
LOW_DB: float = -55.0
HIGH_DB: float = -10.0


class BassLevelSignal:
    """Reads the held low notes at arrival time; writes their level to the record at speaker time."""

    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.lookahead_seconds: float = float(lookahead_seconds)
        self.available: bool = hasattr(ingestion, "bass_powers")
        bins = len(ingestion.bass_powers) if self.available else 1
        self._power: np.ndarray = np.zeros((HOLD_TICKS, bins))
        self._least: np.ndarray = np.zeros(bins)
        self._cap: int = max(16, int(self.lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap)
        self._value: np.ndarray = np.zeros(self._cap)
        self.reset()

    def reset(self) -> None:
        self._power.fill(0.0)
        self._time.fill(0.0)
        self._value.fill(0.0)
        self._db = LOW_DB
        self.heard: float = 0.0                                      # the level of the audio that has just arrived
        self._tick = self._write = self._read = self._count = 0

    def _level(self, dt: float) -> float:
        self._power[self._tick] = self.ingestion.bass_powers
        self._tick = (self._tick + 1) % HOLD_TICKS
        np.minimum.reduce(self._power, axis=0, out=self._least)
        held = float(self._least.sum())
        db = max(LOW_DB, 10.0 * math.log10(held)) if held > 1e-12 else LOW_DB        # also catches NaN
        self._db += (1.0 - math.exp(-max(dt, 0.0) / SMOOTH_S)) * (db - self._db)
        return max(0.0, min(1.0, (self._db - LOW_DB) / (HIGH_DB - LOW_DB)))

    def update(self, now: float, dt: float, signals: Any) -> None:
        """One tick: note the audio that has just arrived, then write what the speakers are playing now."""
        if not self.available:
            return
        w = self._write
        self.heard = self._level(dt)
        self._time[w], self._value[w] = now, self.heard
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:                                                       # full: forget the oldest
            self._read = (self._read + 1) % self._cap

        due = max(0.0, self.lookahead_seconds - LAG_S) - 0.5 * min(max(dt, 0.0), 0.05)
        last = -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0 and signals.loudness is not None:              # None until the music has reached the speakers
            signals.bass_level = float(self._value[last])
