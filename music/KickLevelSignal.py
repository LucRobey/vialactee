"""
music/KickLevelSignal.py - The truth-mirrored signal `kick_level`: how loud is the kick drum right now?

Promoted from the music lab on 2026-12-02 with the owner's approval
(research/scoreboard/runs/2026-12-02_kick_level_envelope/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main
analyzer) and by every model built on it, which call `update()` once per tick after the kick finder; nothing the
analyzer already computes is changed. Until then nothing produced the slot.

    kick_level   0.0 to 1.0: jumps at each kick (louder kicks higher) and falls back within a fraction of a second;
                 a held bass note reads low. None until the first audio has reached the speakers.

How, for each tick e of the music when the speakers reach it (everything in dB):
- L(e): level of the three lowest bands of the front end (about 20 Hz to 100 Hz), 10 log10(b0 + b1 + b2);
- excess: L(e) minus the lowest L within BED_S before and after e, how far the low end stands above its bed;
- env: a kick envelope. At a kick of the kick finder (music/BandKickSignals.py, read through `kick_count` and
  `kick_time`) it takes max(L(e), L(e+1)); otherwise it falls ENV_FALL_DB_S a second. It counts only above a floor
  FLOOR_DB under `ref`, the loudest kick heard, which forgets REF_FALL_DB_S a second;
- value = clip((excess + WEIGHT * (env above the floor)) / (SPAN_DB + WEIGHT * FLOOR_DB), 0, 1).
- Speaker time: L is measured when the audio arrives and kept in a ring with its time; an entry is valued when it is
  closest to look-ahead old (not "at least": the clock's rounding would make it one tick late, which cost 3 points in
  the lab), so the BED_S after it and the kicks confirmed after it (150 ms) are known. With little look-ahead the bed
  looks at the part of the future already heard.

The reference runs on from one song to the next; only a reset empties it.

Real-time (AXIOM-02): fixed-size rings created in __init__, scalar maths per tick.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

from music.BandKickSignals import KICK_QUEUE

BED_S: float = 0.25           # the bed is the lowest low level within this either side
ENV_FALL_DB_S: float = 200.0  # the kick envelope falls this fast after a hit
FLOOR_DB: float = 60.0        # ...and counts only above this far under the loudest recent kick
REF_FALL_DB_S: float = 0.5    # the loudest-kick reference forgets this fast
WEIGHT: float = 0.5           # share of the envelope in the value
SPAN_DB: float = 30.0         # dB of excess that, with a full envelope, reads 1
N_LOW: int = 3                # the three lowest bands


class KickLevelSignal:
    """Measures the low level at arrival time; values it at speaker time with the kicks around it."""

    def __init__(self, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        self._cap: int = int(self.lookahead_seconds * 60 * 1.5) + 120
        self._t: np.ndarray = np.zeros(self._cap, dtype=np.float64)     # arrival time of each entry
        self._l: np.ndarray = np.zeros(self._cap, dtype=np.float64)     # its low level in dB
        self.reset()

    def reset(self) -> None:
        self._t.fill(0.0)
        self._l.fill(0.0)
        self._w = 0                 # next write index
        self._n = 0                 # entries written so far (absolute count)
        self._next = 0              # absolute index of the next entry to reach the speakers
        self._kick = 0              # index of the first confirmed kick not yet matched to an entry
        self._env = -1e9
        self._ref = None
        self._prev_t = None

    def update_from(self, analyzer: Any, now: float, dt: float) -> None:
        """One tick, reading the bands and the kick finder of a MultiBandOnsetAudioAnalyzer (or a model built on it)."""
        bands = getattr(analyzer.ingestion, 'multiband_fft_values', None)
        if bands is None or len(bands) == 0:
            bands = analyzer.ingestion.fft_band_values
        self.update(now, dt, bands, analyzer._band_kick, analyzer.signals)

    def update(self, now: float, dt: float, bands: Sequence[float], kicks: Any, signals: Any) -> None:
        """One tick. `bands`: spectrum of the front end; `kicks`: the analyzer's BandKickSignals, already updated."""
        power = 0.0
        for b in range(min(N_LOW, len(bands))):
            power += float(bands[b])
        w = self._w
        self._t[w] = now
        self._l[w] = 10.0 * math.log10(power + 1e-6)
        self._w = (w + 1) % self._cap
        self._n += 1
        if self._next < self._n - self._cap + 1:        # ticks faster than planned: skip the oldest
            self._next = self._n - self._cap + 1

        value = None
        # keep the newest entry: its successor L(e+1) is needed. Closest to look-ahead old, not "at least".
        while self._next < self._n - 1 and now - self._t[self._next % self._cap] >= self.lookahead_seconds - 0.5 * dt:
            value = self._value(self._next, kicks)
            self._next += 1
        if value is not None and signals is not None:
            signals.kick_level = value

    def _value(self, a: int, kicks: Any) -> float:
        """Value of the entry with absolute index a."""
        cap, T, L = self._cap, self._t, self._l
        t, lv = T[a % cap], L[a % cap]
        bed = lv
        j = a - 1
        while j >= max(0, self._n - cap) and t - T[j % cap] <= BED_S:
            bed = min(bed, L[j % cap])
            j -= 1
        j = a + 1
        while j < self._n and T[j % cap] - t <= BED_S:
            bed = min(bed, L[j % cap])
            j += 1
        excess = lv - bed

        step = 0.0 if self._prev_t is None else max(0.0, t - self._prev_t)
        self._prev_t = t
        if self._ref is not None:
            self._ref -= REF_FALL_DB_S * step
        count = kicks.kick_count
        self._kick = max(self._kick, count - KICK_QUEUE)
        is_kick = False
        while self._kick < count and kicks.kick_time(self._kick) <= t + 1e-6:
            if abs(kicks.kick_time(self._kick) - t) <= 1e-6:
                is_kick = True
            self._kick += 1
        if is_kick:
            self._env = max(lv, L[(a + 1) % cap])
            self._ref = self._env if self._ref is None else max(self._ref, self._env)
        else:
            self._env -= ENV_FALL_DB_S * step
        above = 0.0
        if self._ref is not None:
            base = self._ref - FLOOR_DB
            above = max(self._env, base) - base
        return min(1.0, max(0.0, (excess + WEIGHT * above) / (SPAN_DB + WEIGHT * FLOOR_DB)))
