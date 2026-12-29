"""
research/experiments/models/FamilyEarAudioAnalyzer.py - Candidate of the music lab: one ear for the four families, read by
`vocal_level` and `bass_present` (and so by `layers`, which counts).

Run research/scoreboard/runs/2026-12-29_family_ear (work list M50). Twenty times a second:

    b, l, n = means over the step of ln(1 + 32 bands), ln(11 low powers, 54 to 162 Hz), ln(1 + 120 fine bands)
    v       = ln(1 + mean(e^b - 1)),  L = its 3 s average
    p       = 16 small patterns at 10 heights of (n - L)                 (as music/VocalPresentSignal.py)
    h       = GRU(tanh(A (p, b - L, l - 2 L, v - L, v) + a), h)          80 values
    o       = W h + w                                                    bass, voice, other, drums, level of the voice

    vocal_level  = clip(o_level, 0, 1), joined by straight lines
    bass_present = yes when m + GAIN clip(o_bass, -4, 4) > ON, no when < OFF       m: today's 0.5 s mean of bass_level
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from music.BassPresentSignal import WINDOW_S, BassPresentSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.VocalLevelSignal import LAG_S, SLIDE_TICKS
from music.VocalPresentSignal import LEVEL_KEEP, STEP_S, _load, _Memory, _Patterns

NET = Path(__file__).resolve().parents[2] / "scoreboard" / "runs" / "2026-12-29_family_ear" / "net.npz"
GAIN, ON, OFF = 0.03, 0.56, 0.41
LATE_STEPS: int = 2                       # the mean of the bass level is this much later than the ear


class FamilyEar:
    def __init__(self, ingestion: Any) -> None:
        self.ingestion = ingestion
        net = _load(NET)
        self._mean, self._scale, self._memory = net["mean"], net["scale"], _Memory(net)
        self._w, self._b = net["all_w"], net["all_b"]
        self._f1, self._f2 = _Patterns(net["c1_w"], net["c1_b"], 120, 3), _Patterns(net["c2_w"], net["c2_b"], 40, 4)
        self._x = np.zeros(165)                                  # 32 bands, 11 low, 120 fine, 2 levels: as learned
        self._sum, self._raw = np.zeros(163), np.zeros(163)
        self._y = np.zeros(self._f2.out.size + 45)
        self._found = self._y[:self._f2.out.size].reshape(self._f2.out.shape[::-1])
        self.out = np.zeros(5)
        self.bass_late = np.zeros(LATE_STEPS + 1)
        self.reset()

    def reset(self) -> None:
        for part in (self._memory, self._f1, self._f2):
            part.reset()
        self._sum.fill(0.0)
        self.out.fill(0.0)
        self.bass_late.fill(0.0)
        self._ticks, self._age, self._slow, self.stepped = 0, 0.0, -1.0, False

    def _step(self) -> None:
        x, y = self._x, self._y
        np.divide(self._sum, self._ticks, out=x[:163])
        level = math.log(float(np.expm1(x[:32]).mean()) + 1.0)
        self._slow = level if self._slow < 0.0 else LEVEL_KEEP * self._slow + (1.0 - LEVEL_KEEP) * level
        x[:32] -= self._slow
        x[32:43] -= 2.0 * self._slow
        x[43:163] -= self._slow
        x[163], x[164] = level - self._slow, level
        x -= self._mean
        x /= self._scale
        np.copyto(self._found, self._f2.step(self._f1.step(x[43:163].reshape(120, 1))).T)
        y[-45:-2], y[-2:] = x[:43], x[163:]
        self._memory.step(y)
        np.dot(self._w, self._memory._h, out=self.out)
        self.out += self._b
        self.bass_late[:-1] = self.bass_late[1:]
        self.bass_late[-1] = min(4.0, max(-4.0, float(self.out[0])))

    def listen(self, dt: float) -> None:
        g, r = self.ingestion, self._raw
        np.log1p(g.multiband_fft_values, out=r[:32])
        np.add(g.bass_powers, 1e-10, out=r[32:43])
        np.log(r[32:43], out=r[32:43])
        np.log1p(g.note_bands, out=r[43:])
        if math.isfinite(float(r.sum())):
            self._sum += r
            self._ticks += 1
        self._age += min(max(dt, 0.0), 0.1)
        self.stepped = self._age >= STEP_S - 0.004 and self._ticks > 0
        if self.stepped:
            self._step()
            self._sum.fill(0.0)
            self._ticks, self._age = 0, 0.0


class BassWithEar(BassPresentSignal):
    def __init__(self, ear: FamilyEar, lookahead_seconds: float) -> None:
        self.ear = ear
        super().__init__(lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        self.ear.reset()

    def update(self, now: float, dt: float, level: float, signals: Any) -> None:
        self.ear.listen(dt)
        cap, w = self._cap, self._w
        while self._tail < w and (self._time[self._tail % cap] <= now - WINDOW_S or self._tail <= w - cap):
            self._sum -= float(self._level[self._tail % cap])
            self._tail += 1
        self._time[w % cap], self._level[w % cap] = now, level
        self._sum += level
        self._w = w + 1
        self.on = self._sum / (self._w - self._tail) + GAIN * float(self.ear.bass_late[0]) > (OFF if self.on else ON)
        self._on[w % cap] = self.on
        self._r, last = max(self._r, self._w - cap), -1
        due = self.wait - 0.5 * min(max(dt, 0.0), 0.05)
        while self._r < self._w and now - self._time[self._r % cap] >= due:
            last = self._r % cap
            self._r += 1
        if last >= 0 and signals.loudness is not None:
            signals.bass_present = bool(self._on[last])


class LevelFromEar:
    def __init__(self, ear: FamilyEar, lookahead_seconds: float) -> None:
        self.ear, self.wait = ear, max(0.0, float(lookahead_seconds) - LAG_S)
        self._cap = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time, self._value = np.zeros(self._cap), np.zeros(self._cap)
        self.reset()

    def reset(self) -> None:
        self._w = self._read = self._left = 0
        self.level = self._slope = 0.0

    def update(self, now: float, dt: float, signals: Any) -> None:
        if self.ear.stepped:
            target = min(1.0, max(0.0, float(self.ear.out[4])))
            self._slope, self._left = (target - self.level) / SLIDE_TICKS, SLIDE_TICKS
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
        if last >= 0 and signals.loudness is not None:
            signals.vocal_level = min(1.0, max(0.0, float(self._value[last])))


class FamilyEarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose voice level and bass answer read the shared ear."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        ear = FamilyEar(self.ingestion)
        self._bass_present = BassWithEar(ear, self.lookahead_seconds)
        self._vocal_level = LevelFromEar(ear, self.lookahead_seconds)
