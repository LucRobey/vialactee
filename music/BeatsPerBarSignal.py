"""
music/BeatsPerBarSignal.py - The truth-mirrored signal `beats_per_bar`: are there three or four beats in a bar?

Promoted from the music lab on 2026-12-28 with the owner's approval (research/scoreboard/runs/2026-12-28_beats_per_bar_three/PROPOSAL.md).
Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by every model built on it, which call `update()` once per tick, after
`bar_position`.

    beats_per_bar   4 or 3; None until the first audio has reached the speakers, 4 until it knows better

How: music/BarPositionSignal.py measures five accents of each beat: low, mid and high onset, change of the spectrum, change of the notes.
They are read BACK beats later, when the sound after the beat has been heard, so nothing needs a look-ahead.

    z_j(n)  accent j of beat n: minus its running mean, over its running spread, kept within +-LIMIT
    C_k     sum over j of z_j(n) z_j(n - k), fading over MEMORY beats;   E = the same with k = 0
    three   = (C_3 + C_6 / 2 - C_4 - C_8 / 2) / E
    3 when three > ON, 4 when three < OFF, unchanged in between; 4 before FIRST beats and after a stop of STOP_S

- it says 3 on 6 of 7 songs in three (59% of the time over the seven; 35% with live sound). All seven were used for tuning;
- on 26 songs in four never looked at, it says 3 by mistake 2% of the time (Power: half of it);
- other counts (5, 7) are not looked for, and `bar_position` still counts to four in a song in three.

Real-time (AXIOM-02): fixed-size arrays created in __init__; a few small vector operations per beat, nothing per tick.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

MEMORY: float = 48.0
Z_MEMORY: float = 64.0
LIMIT: float = 2.5
ON, OFF = 0.20, -0.05
FIRST: int = 24
STOP_S: float = 2.5
BACK: int = 2
LAGS = ((3, 1.0), (6, 0.5), (4, -1.0), (8, -0.5))


class Meter:
    """Two values a beat: feed `beat` with the five accents (the last one negative when unknown)."""

    def __init__(self) -> None:
        self._mean, self._var, self._z, self._d = np.zeros(5), np.ones(5), np.zeros(5), np.zeros(5)
        self._past = np.zeros((8, 5))
        self.reset()

    def reset(self) -> None:
        self._mean.fill(0.0)
        self._var.fill(1.0)
        self._seen = [0] * 5
        self.new_song()

    def new_song(self) -> None:
        self._past.fill(0.0)
        self._sum, self._energy, self._n = 0.0, 0.0, 0
        self.three, self.beats = 0.0, 4

    def beat(self, accents: Any) -> None:
        z = self._z
        for j in range(5):
            x = float(accents[j])
            z[j] = 0.0
            if (j == 4 and x < 0.0) or not math.isfinite(x):
                continue
            self._seen[j] += 1
            a = max(1.0 / Z_MEMORY, 1.0 / self._seen[j])
            d = x - self._mean[j]
            self._mean[j] += a * d
            self._var[j] = (1.0 - a) * (self._var[j] + a * d * d)
            if self._seen[j] > 3:
                z[j] = min(LIMIT, max(-LIMIT, (x - self._mean[j]) / (math.sqrt(self._var[j]) + 1e-6)))
        keep, new = 1.0 - 1.0 / MEMORY, 0.0
        for lag, weight in LAGS:
            new += weight * float(z.dot(self._past[(self._n - lag) % 8]))
        self._sum = keep * self._sum + new
        self._energy = keep * self._energy + float(z.dot(z))
        self._past[self._n % 8] = z
        self._n += 1
        self.three = self._sum / (self._energy + 1e-9) if self._n >= FIRST else 0.0
        self.beats = 3 if self.three > (OFF if self.beats == 3 else ON) else 4


class BeatsPerBarSignal:
    """Follows the beats `bar_position` counts, and writes the slot."""

    def __init__(self) -> None:
        self.meter = Meter()
        self._entries = [-1] * (BACK + 1)
        self.reset()

    def reset(self) -> None:
        self.meter.reset()
        self._forget()
        self._counted, self._heard = 0, None

    def _forget(self) -> None:
        for i in range(BACK + 1):
            self._entries[i] = -1

    def update(self, now: float, bars: Any, signals: Any) -> None:
        """`bars`: the BarPositionSignal of the analyzer, already updated on this tick."""
        if bars.counted != self._counted:
            self._counted = bars.counted
            if self._heard is not None and now - self._heard > STOP_S:
                self.meter.new_song()
                self._forget()
            self._heard = now
            self._entries.append(bars.beat_entry)
            self._entries.pop(0)
            accents = bars.accents(self._entries[0]) if self._entries[0] >= 0 else None      # of the beat BACK beats ago
            if accents is not None:
                self.meter.beat(accents)
        if signals is not None and signals.bar_position is not None:    # None until the music has reached the speakers
            signals.beats_per_bar = self.meter.beats
