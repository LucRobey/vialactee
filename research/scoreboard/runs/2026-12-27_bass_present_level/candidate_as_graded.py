"""
research/experiments/models/BassPresentAudioAnalyzer.py - Candidate of the music lab: is a bass line playing?

Run research/scoreboard/runs/2026-12-27_bass_present_level (work list M42). Fills `bass_present`: True, False, None until the
first audio has reached the speakers. 20 steps a second, each the mean of 3 ticks; B the 32 bands, P_k the powers of the eleven
frequencies from 54 to 162 Hz (AudioIngestion.bass_powers), l = bass_level as music/BassLevelSignal.py measures it:

    x  = 4 (l, mean of l over 0.5 s, over 3 s),  ln(B + 1),  max - mean of ln P,  ln P
    v  = tanh(A x + a)      h = GRU(v, h)      net = c.h + d                      32 values of memory
    rule = 12 (mean of l over the last 0.5 s - 0.5)
    score = W net + (1 - W) rule       bass_present: yes above ON, no below OFF, unchanged in between

Learned by learn.py / fit.py of the run, from 49 songs of the owner's folder and the ten open songs, where two separation tools
agree. Nothing of the future is used; while there is a look-ahead the answer is released LAG_S earlier.
Real-time (AXIOM-02): fixed-size arrays created in __init__.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from music.BassLevelSignal import BassLevelSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.VocalPresentSignal import _load, _Memory

WEIGHTS = Path(__file__).with_name("bass.npz")
STEP_TICKS: int = 3
RECENT_TICKS: int = 30
W: float = 0.35
ON: float = 0.0               # above: yes
OFF: float = -1.5             # below: no; in between the last answer stays
LAG_S: float = 0.3
SHORT, LONG = math.exp(-0.05 / 0.5), math.exp(-0.05 / 3.0)


class BassPresent:
    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.wait = max(0.0, float(lookahead_seconds) - LAG_S)
        net = _load(WEIGHTS)
        self._mean, self._scale, self._memory = net["mean"], net["scale"], _Memory(net)
        self._own_level = BassLevelSignal(ingestion, 0.0)
        n, k = len(ingestion.multiband_fft_values), len(ingestion.bass_powers)
        self._x, self._bands, self._low = np.zeros(4 + n + k), np.zeros(n), np.zeros(k)
        self._sum_b, self._sum_l = np.zeros(n), np.zeros(k)
        self._recent = np.zeros(RECENT_TICKS)
        self._cap = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time, self._value = np.zeros(self._cap), np.zeros(self._cap, dtype=bool)
        self.reset()

    def reset(self) -> None:
        for a in (self._sum_b, self._sum_l, self._recent):
            a.fill(0.0)
        self._memory.reset()
        self._own_level.reset()
        self._tick = self._n = self._w = self._r = 0
        self._sum = self._short = self._long = 0.0
        self.net, self.score, self.on = -10.0, -10.0, False

    def _listen(self, dt: float) -> None:
        level = self._own_level._level(dt)
        self._recent[self._tick % RECENT_TICKS] = level
        self._tick += 1
        np.log1p(self.ingestion.multiband_fft_values, out=self._bands)
        np.add(self.ingestion.bass_powers, 1e-10, out=self._low)
        np.log(self._low, out=self._low)
        if not math.isfinite(float(self._bands.sum() + self._low.sum())):
            return                                                   # a bad frame would stay in the memory
        self._sum_b += self._bands
        self._sum_l += self._low
        self._sum += level
        self._n += 1
        if self._n < STEP_TICKS:
            return
        now = self._sum / STEP_TICKS
        self._short = SHORT * self._short + (1.0 - SHORT) * now
        self._long = LONG * self._long + (1.0 - LONG) * now
        x, n = self._x, len(self._sum_b)
        np.divide(self._sum_l, STEP_TICKS, out=self._low)
        x[0], x[1], x[2] = 4.0 * now, 4.0 * self._short, 4.0 * self._long
        np.divide(self._sum_b, STEP_TICKS, out=x[3:3 + n])
        x[3 + n] = self._low.max() - self._low.mean()
        x[4 + n:] = self._low
        x -= self._mean
        x /= self._scale
        self.net = self._memory.step(x)
        self.score = W * self.net + (1.0 - W) * 12.0 * (float(self._recent.mean()) - 0.5)
        self.on = self.score > (OFF if self.on else ON)
        self._sum_b.fill(0.0)
        self._sum_l.fill(0.0)
        self._sum, self._n = 0.0, 0

    def update(self, now: float, dt: float, signals: Any) -> None:
        self._listen(dt)
        self._time[self._w % self._cap], self._value[self._w % self._cap] = now, self.on
        self._w += 1
        self._r = max(self._r, self._w - self._cap)
        last = -1
        while self._r < self._w and now - self._time[self._r % self._cap] >= self.wait - 0.5 * min(max(dt, 0.0), 0.05):
            last = self._r % self._cap
            self._r += 1
        if last >= 0 and signals is not None and signals.loudness is not None:
            signals.bass_present = bool(self._value[last])


class BassPresentAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus `bass_present`."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._bass_present = BassPresent(self.ingestion, self.lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_bass_present"):                   # the parent may call it while it is being built
            self._bass_present.reset()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._bass_present.update(current_time, dt, self.signals)
