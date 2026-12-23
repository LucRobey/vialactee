"""
music/DrumsLevelSignal.py - The truth-mirrored signal `drums_level`: how loud are the drums right now?

Promoted from the music lab on 2026-12-22 with the owner's approval
(research/scoreboard/runs/2026-12-22_drums_level_rises/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main
analyzer) and by every model built on it, which call `update()` once per tick.

    drums_level   0.0 to 1.0: jumps at each drum hit, falls back within a fraction of a second; None until the first
                  audio has reached the speakers

How: a drum hit makes the bands jump within a few hundredths of a second; a voice or a held note does so much less.
P_b is the power of band b (1 to 32, low to high), the square of the front end's value:

    rise = sum over b of  b^-0.5 * max(0, P_b(now) - P_b(2 ticks ago))
    v    = max( 10 log10(rise + 1),  v - FALL_DB_S * dt )
    drums_level = clip( (v - LOW_DB) / (HIGH_DB - LOW_DB), 0, 1 )

- unlike `kick_level`, it hears every drum; a guitar or a voice that attacks hard is heard too;
- no automatic gain: 10 dB less at the input reads 0.4 lower;
- it uses nothing of the future; the value only waits until the speakers play what was heard.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

# Settings chosen on the ten open tracks by research/scoreboard/runs/2026-12-22_drums_level_rises/tune.py.
TILT: float = -0.5          # low bands count more
FALL_DB_S: float = 55.0     # how fast the level falls after a hit
LOW_DB: float = 50.0        # drums_level 0, in dB of the front end's band values (not of full scale)
HIGH_DB: float = 75.0       # drums_level 1


class DrumsLevelSignal:
    """Measures the level of the drums at arrival time; writes it to the record at speaker time."""

    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.lookahead_seconds: float = float(lookahead_seconds)
        bands = getattr(ingestion, "multiband_fft_values", None)
        self.available: bool = bands is not None and len(bands) > 0
        n = len(bands) if self.available else 1
        self._weight: np.ndarray = np.arange(1.0, n + 1.0) ** TILT
        self._power: np.ndarray = np.zeros((3, n), dtype=np.float64)     # this tick and the two before, in turn
        self._jump: np.ndarray = np.zeros(n, dtype=np.float64)
        self._cap: int = max(16, int(self.lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap, dtype=np.float64)
        self._value: np.ndarray = np.zeros(self._cap, dtype=np.float64)
        self.reset()

    def reset(self) -> None:
        self._power.fill(0.0)
        self._time.fill(0.0)
        self._value.fill(0.0)
        self._held = 0.0
        self.heard: float = 0.0                                     # level of the audio that has just arrived
        self._ticks = self._write = self._read = self._count = 0

    def update(self, now: float, dt: float, signals: Any) -> None:
        """One tick: measure the audio that has just arrived, then write what the speakers are playing now."""
        if not self.available:
            return
        w = self._write
        self.heard = self._measure(dt)                              # read by music/DrumsPresentSignal.py
        self._time[w], self._value[w] = now, self.heard
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:                                                       # full: forget the oldest
            self._read = (self._read + 1) % self._cap

        due = self.lookahead_seconds - 0.5 * min(max(dt, 0.0), 0.05)    # the entry closest to look-ahead old
        last = -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0:                                               # otherwise the slot keeps what it says
            signals.drums_level = float(self._value[last])

    def _measure(self, dt: float) -> float:
        k = self._ticks
        self._ticks = k + 1
        power = self._power[k % 3]
        np.square(self.ingestion.multiband_fft_values, out=power)
        if k < 2:
            return 0.0
        jump = self._jump
        np.subtract(power, self._power[(k + 1) % 3], out=jump)      # the row written two ticks ago
        np.maximum(jump, 0.0, out=jump)
        self._held = max(10.0 * math.log10(float(jump.dot(self._weight)) + 1.0), self._held - FALL_DB_S * dt)
        return max(0.0, min(1.0, (self._held - LOW_DB) / (HIGH_DB - LOW_DB)))
