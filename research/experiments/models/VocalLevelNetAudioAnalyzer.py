"""
research/experiments/models/VocalLevelNetAudioAnalyzer.py - Candidate of the music lab: how loud is the voice?

Run research/scoreboard/runs/2026-12-28_vocal_level_net (work list M38). Fills `vocal_level`, 0 to 1, None until the first audio has
reached the speakers. music/VocalPresentSignal.py already looks for 16 small patterns at 10 heights of the sound, 20 times a second;
a second memory reads the same answers p and says how loud the voice is instead of whether there is one:

    l     = ln(mean of the 120 fine bands), L its 3 s average
    x     = ( (p, l - L, l) - mean ) / scale          162 numbers
    h     = GRU(tanh(A x + a), h)                     48 values of memory (the equations are in VocalPresentSignal.py)
    level = clip(v . h + v0, 0, 1)                    meant to be (level of the voice in dB + 55) / 45

Between two steps the level slides in a straight line. Learned from the voice Demucs separates, where Open-Unmix agrees: learn.py and fit.py
of the run. Nothing of the future is used; while there is a look-ahead the answer is released LAG_S earlier.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.VocalPresentSignal import VocalPresentSignal, _load, _Memory

WEIGHTS = Path(__file__).resolve().parents[2] / "scoreboard" / "runs" / "2026-12-28_vocal_level_net" / "net.npz"
SLIDE_TICKS = 3
LAG_S = 0.2


class VocalLevel:
    """Called right after VocalPresentSignal.update(), whose patterns it reads."""

    def __init__(self, voice: VocalPresentSignal, lookahead_seconds: float) -> None:
        self._voice = voice
        self.wait = max(0.0, float(lookahead_seconds) - LAG_S)
        net = _load(WEIGHTS)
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
        level = math.log(max(1e-9, float(v._n_log.mean())))              # after its step, _n_log holds exp of the fine bands
        x[:-2] = v._found
        x[-2], x[-1] = level - v._n_level, level
        x -= self._mean
        x /= self._scale
        self.target = min(1.0, max(0.0, self._memory.step(x)))
        self._slope, self._left = (self.target - self.level) / SLIDE_TICKS, SLIDE_TICKS

    def update(self, now: float, dt: float, signals: Any) -> None:
        if not self._voice.available:
            return
        if self._voice._age == 0.0:                                      # it has just made a step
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
        if last >= 0 and signals is not None and signals.loudness is not None:
            signals.vocal_level = min(1.0, max(0.0, float(self._value[last])))


class VocalLevelNetAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus `vocal_level`."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._vocal_level = VocalLevel(self._vocal_present, self.lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_vocal_level"):                    # the parent may call it while it is being built
            self._vocal_level.reset()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._vocal_level.update(current_time, dt, self.signals)
