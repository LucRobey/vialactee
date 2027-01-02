"""
music/FamilyEar.py - One small network that hears the four families (bass, voice, other instruments, drums) and the level of the voice.

Promoted from the music lab on 2026-12-29 with the owner's approval (research/scoreboard/runs/2026-12-29_family_ear/PROPOSAL.md).
MultiBandOnsetAudioAnalyzer (the main analyzer) calls `listen()` once per tick. Read by music/VocalLevelSignal.py (`voice_level`) and
music/BassPresentSignal.py (`bass`); `layers` follows through `bass_present`.

The main analyzer has two of them since 2026-12-29 (owner's approval, research/scoreboard/runs/2026-12-29_strict_ear/PROPOSAL.md): the
second one (STRICT) is the same network, trained again on the same songs with a false voice costing 12 times more. Only its
`voice_level` is used.

How, twenty times a second:

    b, l, n = means over the step of ln(1 + 32 bands), ln(11 low powers, 54 to 162 Hz), ln(1 + 120 fine bands)
    v       = ln(1 + mean(e^b - 1)),  L = its 3 s average
    p       = 16 small patterns at 10 heights of (n - L)             (the equations are in music/VocalPresentSignal.py)
    h       = GRU(tanh(A (p, b - L, l - 2 L, v - L, v) + a), h)      80 values of memory
    out     = W h + w                                                bass, voice, other, drums (above 0: rather yes), level of the voice

- each answer speaks of the sound LATE_S ago;
- the weights (FamilyEarNet.npz) were learned from 142 songs and the ten open ones, separated by Demucs and Open-Unmix: 49 of the
  owner's folder and 93 of the Jamendo corpus (CC BY 4.0, https://zenodo.org/records/2585988): fam_final.py of the run;
- alone it is worse than the level of the low notes at hearing a bass: it takes a low guitar for one, and misses a high bass line.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in listen().
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from music.VocalPresentSignal import LEVEL_KEEP, STEP_S, _load, _Memory, _Patterns

NET = Path(__file__).with_name("FamilyEarNet.npz")
STRICT = Path(__file__).with_name("StrictEarNet.npz")
LATE_S: float = 0.2
LATE_STEPS: int = 2                       # `bass` is given this much later, in step with the 0.5 s mean of the bass level


class FamilyEar:
    """Listens once per tick; `stepped` is true on the ticks where `out` has a new answer."""

    def __init__(self, ingestion: Any, weights: Path = NET) -> None:
        self.ingestion = ingestion
        self.available: bool = (len(getattr(ingestion, "multiband_fft_values", ())) == 32 and len(getattr(ingestion, "bass_powers", ())) == 11
                                and len(getattr(ingestion, "note_bands", ())) == 120)
        net = _load(weights)
        self._mean, self._scale, self._memory = net["mean"], net["scale"], _Memory(net)
        self._w, self._b = net["all_w"], net["all_b"]
        self._f1, self._f2 = _Patterns(net["c1_w"], net["c1_b"], 120, 3), _Patterns(net["c2_w"], net["c2_b"], 40, 4)
        self._x = np.zeros(165)                                  # 32 bands, 11 low, 120 fine, 2 levels: as learned
        self._sum, self._raw = np.zeros(163), np.zeros(163)
        self._y = np.zeros(self._f2.out.size + 45)
        self._found = self._y[:self._f2.out.size].reshape(self._f2.out.shape[::-1])
        self.out = np.zeros(5)
        self._bass = np.zeros(LATE_STEPS + 1)
        self.reset()

    @property
    def bass(self) -> float:
        """Is there a bass? -4 (no) to 4 (yes), LATE_STEPS steps ago."""
        return float(self._bass[0])

    @property
    def voice_level(self) -> float:
        return min(1.0, max(0.0, float(self.out[4])))

    def reset(self) -> None:
        for part in (self._memory, self._f1, self._f2):
            part.reset()
        self._sum.fill(0.0)
        self.out.fill(0.0)
        self._bass.fill(0.0)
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
        self._bass[:-1] = self._bass[1:]
        self._bass[-1] = min(4.0, max(-4.0, float(self.out[0])))

    def listen(self, dt: float) -> None:
        if not self.available:
            return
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
