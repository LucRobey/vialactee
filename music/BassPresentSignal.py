"""
music/BassPresentSignal.py - The truth-mirrored signal `bass_present`: is a bass line playing, yes or no?

Promoted from the music lab on 2026-12-27 with the owner's approval
(research/scoreboard/runs/2026-12-27_bass_present_simple/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main
analyzer) and by every model built on it, which call `update()` once per tick after BassLevelSignal.

    bass_present   True / False, None until the first audio has reached the speakers

How: with l the level music/BassLevelSignal.py hears at arrival time,

    m = mean of l over the last WINDOW_S,   e = what music/FamilyEar.py thinks (-4 no bass, 4 a bass; since 2026-12-29)
    bass_present = yes when m + EAR e > ON, no when it is < OFF, unchanged in between          two limits, so it flickers less

- on the check songs, where two separation tools agree, it misses 3.5% of the bass and says bass 21% of the time when there is
  none: a low guitar or keyboard passes for a bass (Stayin' Alive, Sweet Child O' Mine, Genesis);
- it follows rests of the bass line, so it can switch every second: read it for long changes, not for flashes;
- it is late by about LAG_S. While there is a look-ahead the answer is released that much earlier. Nothing else uses the future.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

from typing import Any

import numpy as np

WINDOW_S: float = 0.5
ON: float = 0.56
OFF: float = 0.41
EAR: float = 0.03
LAG_S: float = 0.3


class BassPresentSignal:
    """Averages the bass level at arrival time; writes the answer to the record at speaker time."""

    def __init__(self, lookahead_seconds: float) -> None:
        self.wait: float = max(0.0, float(lookahead_seconds) - LAG_S)
        self._cap: int = int((self.wait + WINDOW_S) * 60 * 1.5) + 16
        self._time: np.ndarray = np.zeros(self._cap)
        self._level: np.ndarray = np.zeros(self._cap)
        self._on: np.ndarray = np.zeros(self._cap, dtype=bool)
        self.reset()

    def reset(self) -> None:
        for a in (self._time, self._level, self._on):
            a.fill(0)
        self._w = self._tail = self._r = 0                           # written, left the mean, released
        self._sum: float = 0.0
        self.on: bool = False

    def update(self, now: float, dt: float, level: float, signals: Any, ear: float = 0.0) -> None:
        cap, w = self._cap, self._w
        while self._tail < w and (self._time[self._tail % cap] <= now - WINDOW_S or self._tail <= w - cap):
            self._sum -= float(self._level[self._tail % cap])
            self._tail += 1
        self._time[w % cap], self._level[w % cap] = now, level
        self._sum += level
        self._w = w + 1
        self.on = self._sum / (self._w - self._tail) + EAR * ear > (OFF if self.on else ON)
        self._on[w % cap] = self.on

        self._r, last = max(self._r, self._w - cap), -1
        due = self.wait - 0.5 * min(max(dt, 0.0), 0.05)
        while self._r < self._w and now - self._time[self._r % cap] >= due:
            last = self._r % cap
            self._r += 1
        if last >= 0 and signals.loudness is not None:               # None until the music has reached the speakers
            signals.bass_present = bool(self._on[last])
