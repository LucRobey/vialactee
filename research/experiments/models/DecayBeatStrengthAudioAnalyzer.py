"""Candidate of run 2026-12-08_beat_strength_decay (work list M16): `beat_strength` where only the low rise that dies
away counts fully.

Production's `beat_strength` (music/BeatStrengthSignal.py) reads the rise of the four lowest bands. Bass and guitar
notes rise there too, but they hold their level, while a drum hit dies away. Here each tick's rise is weighted by how
much of the low level is gone AFTER ticks later (the kick finder's decay test, music/BandKickSignals.py, made soft):

    L(k)   = level of bands 0..3 at tick k (the front end's mean magnitudes)
    P(k)   = max(L(k), L(k+1), L(k+2))                  the level at the hit's peak
    died   = clip(1 - L(k+AFTER) / P(k), 0, 1)           share of that peak gone AFTER ticks later
    w      = min(1, died / FULL_DIED)                    a rise that lost FULL_DIED or more counts fully
    x(k)   = 10 log10( r(k) * ((1 - MIX) + MIX * w) + 1e-6 )    r(k) = rise of bands 0..3 (production's x before)

Everything after x (held level, heard 95th percentile reference, window, map) is production's, unchanged. x(k) is
known AFTER ticks (100 ms) after the audio arrives, well inside the 5 s look-ahead; the value is still written when
the speakers reach tick k.

Real-time (AXIOM-02): fixed rings created in __init__; scalar maths per tick.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

from music.BeatStrengthSignal import BIN_DB, FORGET_S, HOLD_S, LO_DB, N_BINS, N_LOW, WIN, BeatStrengthSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

AFTER: int = 6           # ticks (100 ms at 60 a second) after the hit where the low level is looked at again
PEAK: int = 2            # the hit's peak level: the largest of this tick and the next PEAK ticks
FULL_DIED: float = 0.3   # a rise whose low level fell by 30% or more counts fully...
MIX: float = 0.5         # ...one that holds still counts (1 - MIX) = half


class DecayBeatStrengthSignal(BeatStrengthSignal):
    """Production's beat strength, with the low rise weighted by how much of it dies away."""

    def __init__(self, lookahead_seconds: float) -> None:
        self._pn = AFTER + 1
        self._p_t = np.zeros(self._pn, dtype=np.float64)      # arrival time, rise and low level of the last ticks
        self._p_r = np.zeros(self._pn, dtype=np.float64)
        self._p_l = np.zeros(self._pn, dtype=np.float64)
        super().__init__(lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        self._p_t.fill(0.0)
        self._p_r.fill(0.0)
        self._p_l.fill(0.0)
        self._pw = 0               # next write index of the pending ring
        self._pc = 0               # ticks pushed so far
        self._prev_e = None        # arrival time of the previous entry valued

    def update_levels(self, now: float, dt: float, rises: Sequence[float], levels: Sequence[float],
                      signals: Any) -> None:
        """One tick. `rises`: the analyzer's dE; `levels`: the 32 band levels of this tick."""
        r = 0.0
        low = 0.0
        for b in range(min(N_LOW, len(rises), len(levels))):
            r += float(rises[b])
            low += float(levels[b])
        pn, w = self._pn, self._pw
        self._p_t[w] = now
        self._p_r[w] = r
        self._p_l[w] = low
        self._pw = (w + 1) % pn
        self._pc += 1
        if self._pc >= pn:
            e = self._pw                                  # oldest in the ring: the tick AFTER ticks ago
            peak = self._p_l[e]
            for j in range(1, PEAK + 1):
                peak = max(peak, self._p_l[(e + j) % pn])
            died = min(1.0, max(0.0, 1.0 - low / max(peak, 1e-9)))
            wgt = min(1.0, died / FULL_DIED)
            x = 10.0 * math.log10(self._p_r[e] * ((1.0 - MIX) + MIX * wgt) + 1e-6)
            self._push(self._p_t[e], dt, x)
        self._emit(now, dt, signals)

    def _push(self, te: float, dt: float, x: float) -> None:
        """Production's arrival-time bookkeeping for one entry (time te, onset x)."""
        cap, w = self._cap, self._w
        self._t[w] = te
        self._x[w] = x
        self._w = (w + 1) % cap
        self._n += 1
        held = x
        j = self._n - 2
        while j >= max(0, self._n - cap) and te - self._t[j % cap] < HOLD_S:
            held = max(held, self._x[j % cap])
            j -= 1
        step = dt if self._prev_e is None else max(0.0, te - self._prev_e)
        self._prev_e = te
        if step > 0.0:
            self._hist *= math.exp(-step / FORGET_S)
        k = int((held - LO_DB) / BIN_DB)
        self._hist[min(N_BINS - 1, max(0, k))] += 1.0
        if self._next < self._n - cap + WIN + 1:
            self._next = self._n - cap + WIN + 1

    def _emit(self, now: float, dt: float, signals: Any) -> None:
        """Production's speaker-time valuing, on the real clock."""
        cap = self._cap
        value = None
        while self._next < self._n - WIN and now - self._t[self._next % cap] >= self.lookahead_seconds - 0.5 * dt:
            value = self._value(self._next)
            self._next += 1
        if value is not None and signals is not None:
            signals.beat_strength = value


class DecayBeatStrengthAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model, `beat_strength` counting fully only the low rise that dies away (M16)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._beat_strength = _Adapter(self, self.lookahead_seconds)


class _Adapter(DecayBeatStrengthSignal):
    """Keeps production's call `update(now, dt, dE, signals)` and adds the band levels from the analyzer."""

    def __init__(self, analyzer: Any, lookahead_seconds: float) -> None:
        self._analyzer = analyzer
        super().__init__(lookahead_seconds)

    def update(self, now: float, dt: float, rises: Sequence[float], signals: Any) -> None:
        self.update_levels(now, dt, rises, self._analyzer.ingestion.multiband_fft_values, signals)
