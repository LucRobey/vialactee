"""
music/VocalLevelSignal.py - The truth-mirrored signal `vocal_level`: how loud is the voice?

Promoted from the music lab on 2026-12-28, and on the network of music/FamilyEar.py since 2026-12-29, both with the owner's approval
(research/scoreboard/runs/2026-12-29_family_ear/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by every model
built on it, which call `update()` once per tick, after FamilyEar.listen().

    vocal_level   0 to 1, None until the first audio has reached the speakers

How: the ear says 20 times a second how loud the voice is, meant to be (level of the voice in dB + 55) / 45, cut to 0..1. Between two
answers the level slides in a straight line.

- on the eight check songs with singing it follows the voice at 76 out of 100 (correlation, where two separation tools agree);
- while nobody sings it passes 0.3 for 5.5% of the time there. Something else passes for a voice in Sugar (25%) and Roadgame (18%);
- it is late by LAG_S. While there is a look-ahead the answer is released that much earlier. Nothing else uses the future.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

from typing import Any

import numpy as np

from music.FamilyEar import FamilyEar

SLIDE_TICKS: int = 3
LAG_S: float = 0.2


class VocalLevelSignal:
    """Reads the ear at arrival time; writes the level to the record at speaker time."""

    def __init__(self, ear: FamilyEar, lookahead_seconds: float) -> None:
        self._ear = ear
        self.wait = max(0.0, float(lookahead_seconds) - LAG_S)
        self._cap = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time, self._value = np.zeros(self._cap), np.zeros(self._cap)
        self.reset()

    def reset(self) -> None:
        self._w = self._read = 0
        self.level = self._slope = 0.0
        self._left = 0

    def update(self, now: float, dt: float, signals: Any) -> None:
        if not self._ear.available:
            return
        if self._ear.stepped:
            self._slope, self._left = (self._ear.voice_level - self.level) / SLIDE_TICKS, SLIDE_TICKS
        if self._left:
            self.level += self._slope
            self._left -= 1
        i = self._w % self._cap
        self._time[i], self._value[i] = now, self.level
        self._w += 1
        self._read, last = max(self._read, self._w - self._cap), -1
        while self._read < self._w and now - self._time[self._read % self._cap] >= self.wait - 0.5 * min(max(dt, 0.0), 0.05):
            last = self._read % self._cap
            self._read += 1
        if last >= 0 and signals.loudness is not None:              # None until the music has reached the speakers
            signals.vocal_level = min(1.0, max(0.0, float(self._value[last])))
