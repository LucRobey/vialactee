"""
music/LayersSignal.py - Two truth-mirrored signals: `other_present` (is another instrument than drums, bass and voice playing?) and `layers`
(how many of the four families are playing?).

Promoted from the music lab on 2026-12-28 with the owner's approval
(research/scoreboard/runs/2026-12-28_layers_count/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by every
model built on it, which call `update()` once per tick, after every other `*_present` signal.

    other_present   True / False, None until the first audio has reached the speakers
    layers          0 to 4, None until then

How: with l the level music/OtherLevelSignal.py hears at arrival time,

    m = mean of l over the last WINDOW_S
    other_present = yes when m > ON, no when m < OFF, unchanged in between
    layers        = drums_present + bass_present + vocal_present + other_present

- on the check songs, where two separation tools agree on all four, `layers` is exact 60% of the time and within one 96% (always the
  commonest number of the song: 49%). `other_present` is right 88% of the time when they play and 73% when they do not;
- `layers` changes about 32 times a minute, the truth 23: a light should slide between the numbers;
- `other_present` is late by about LAG_S. While there is a look-ahead the answer is released that much earlier. Nothing else uses the
  future.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

from typing import Any

import numpy as np

WINDOW_S: float = 1.0
ON: float = 0.45
OFF: float = 0.37
LAG_S: float = 0.5


class LayersSignal:
    """Averages the level of the other instruments at arrival time; writes the answer and the count at speaker time."""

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

    def update(self, now: float, dt: float, level: float, signals: Any) -> None:
        cap, w = self._cap, self._w
        while self._tail < w and (self._time[self._tail % cap] <= now - WINDOW_S or self._tail <= w - cap):
            self._sum -= float(self._level[self._tail % cap])
            self._tail += 1
        self._time[w % cap], self._level[w % cap] = now, level
        self._sum += level
        self._w = w + 1
        self.on = self._sum / (self._w - self._tail) > (OFF if self.on else ON)
        self._on[w % cap] = self.on

        self._r, last = max(self._r, self._w - cap), -1
        due = self.wait - 0.5 * min(max(dt, 0.0), 0.05)
        while self._r < self._w and now - self._time[self._r % cap] >= due:
            last = self._r % cap
            self._r += 1
        if last >= 0 and signals.loudness is not None:               # None until the music has reached the speakers
            signals.other_present = bool(self._on[last])
            drums, bass, voice = signals.drums_present, signals.bass_present, signals.vocal_present
            if drums is not None and bass is not None and voice is not None:
                signals.layers = int(drums) + int(bass) + int(voice) + int(signals.other_present)
