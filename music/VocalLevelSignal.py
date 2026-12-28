"""
music/VocalLevelSignal.py - The truth-mirrored signal `vocal_level`: how loud is the voice?

Promoted from the music lab on 2026-12-28 with the owner's approval
(research/scoreboard/runs/2026-12-28_vocal_level_net/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by
every model built on it, which call `update()` once per tick, right after VocalPresentSignal.

    vocal_level   0 to 1, None until the first audio has reached the speakers

How: VocalPresentSignal looks for 16 small patterns at 10 heights of the sound, 20 times a second. A second memory reads the same
answers p and says how loud the voice is instead of whether there is one:

    l     = ln(mean of the 120 fine bands), L its 3 s average
    x     = ( (p, l - L, l) - mean ) / scale              162 numbers
    h     = GRU(tanh(A x + a), h)                         48 values of memory (the equations are in VocalPresentSignal.py)
    level = clip(v . h + v0, 0, 1)                        meant to be (level of the voice in dB + 55) / 45

Between two steps the level slides in a straight line.

- on the eight check songs with singing it follows the voice at 70 out of 100 (correlation, where two separation tools agree);
- without a voice it reads 0.05 on average there, with one 0.59. Known mistakes: something else passes for a voice in Sugar and
  Flashback; the voice of Where Is My Mind is poorly followed;
- the weights (VocalLevelNet.npz) were learned from the voice Demucs separates: learn.py and fit.py of the run. They go with
  VocalPresentNotesNet.npz: learn them again if that file changes;
- it is late by LAG_S. While there is a look-ahead the answer is released that much earlier. Nothing else uses the future.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from music.VocalPresentSignal import VocalPresentSignal, _load, _Memory

NET = Path(__file__).with_name("VocalLevelNet.npz")
SLIDE_TICKS: int = 3
LAG_S: float = 0.2


class VocalLevelSignal:
    """Called right after VocalPresentSignal.update(), whose patterns it reads."""

    def __init__(self, voice: VocalPresentSignal, lookahead_seconds: float) -> None:
        self._voice = voice
        self.wait = max(0.0, float(lookahead_seconds) - LAG_S)
        net = _load(NET)
        self._mean, self._scale, self._memory = net["mean"], net["scale"], _Memory(net)
        self._x = np.zeros(len(self._mean))
        self._cap = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time, self._value = np.zeros(self._cap), np.zeros(self._cap)
        self.reset()

    def reset(self) -> None:
        self._memory.reset()
        self._w = self._read = 0
        self.target = self.level = self._slope = 0.0
        self._left = 0

    def _step(self) -> None:
        v, x = self._voice, self._x
        level = v.fine_level
        x[:-2] = v.found
        x[-2], x[-1] = level - v.fine_level_3s, level
        x -= self._mean
        x /= self._scale
        self.target = min(1.0, max(0.0, self._memory.step(x)))
        self._slope, self._left = (self.target - self.level) / SLIDE_TICKS, SLIDE_TICKS

    def update(self, now: float, dt: float, signals: Any) -> None:
        if not self._voice.available:
            return
        if self._voice.stepped:
            self._step()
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
