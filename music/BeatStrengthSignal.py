"""
music/BeatStrengthSignal.py - The truth-mirrored signal `beat_strength`: how hard do the drums hit around now?

Promoted from the music lab on 2026-12-04 with the owner's approval
(research/scoreboard/runs/2026-12-04_beat_strength/PROPOSAL.md; the owner accepted that its truth comes from one drum
separation model). Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by every model built on it, which call
`update()` once per tick after the onset flux; nothing the analyzer already computes is changed. Until then nothing
produced the slot.

    beat_strength   0.0 to 1.0: how hard the drums hit around now; read at a beat, how hard the drums mark that beat.
                    Near 1 where the whole kit hits, low where the drums are quiet or absent. Not held from beat to
                    beat. None until the first audio has reached the speakers.

How, everything in dB:
- x(k): the low onset of tick k, 10 log10(dE_0 + dE_1 + dE_2 + dE_3 + 1e-6), from the rise of the four lowest bands
  (the analyzer's `dE`; mel bands centred at about 100, 180, 280 and 380 Hz). Measured when the audio arrives.
- h(k): the largest x over the last HOLD_S, counted in a histogram of 0.5 dB bins whose counts fade with a time
  constant of FORGET_S. ref: the REF_Q-th percentile of that histogram, the level of the song's loud hits; it is read
  when an entry reaches the speakers, so it already holds the look-ahead.
- m(e): the largest x within WIN ticks either side of the entry e reaching the speakers.
- value = clip((m(e) - ref - FLOOR_DB) / (FULL_DB - FLOOR_DB), 0, 1): 0 at 12 dB under the reference, 1 at 3 dB under.
  The zero was at 20 dB under until run 2026-12-22_beat_strength_map (work list M22, owner approved 2026-12-22): soft
  beats read too high. 77.0 -> 78.5 on the open tracks, 78.5 -> 80.7 on the check tracks.
- Speaker time: an entry is valued when it is closest to look-ahead old and the WIN entries after it are known.

The reference runs on from one song to the next (it fades); only a reset empties it.

Real-time (AXIOM-02): fixed-size rings and histogram created in __init__, updated in place; scalar maths per tick.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

N_LOW: int = 4              # the four lowest bands
HOLD_S: float = 0.5         # h: the largest x over this long, for the reference
REF_Q: float = 95.0         # the reference is this percentile of the heard h...
FORGET_S: float = 60.0      # ...each count fading with this time constant
WIN: int = 4                # m: the largest x within this many ticks (60 a second: 67 ms) either side
FLOOR_DB: float = -12.0     # this far under the reference reads 0 (-20 until 2026-12-22)
FULL_DB: float = -3.0       # this far under the reference reads 1
LO_DB, BIN_DB, N_BINS = -60.0, 0.5, 200     # histogram: 0.5 dB bins from -60 dB to +40 dB


class BeatStrengthSignal:
    """Measures the low onset at arrival time; values it at speaker time under the song's loud hits."""

    def __init__(self, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        self._cap: int = int(self.lookahead_seconds * 60 * 1.5) + 120
        self._t: np.ndarray = np.zeros(self._cap, dtype=np.float64)     # arrival time of each entry
        self._x: np.ndarray = np.zeros(self._cap, dtype=np.float64)     # its low onset in dB
        self._hist: np.ndarray = np.zeros(N_BINS, dtype=np.float64)
        self._cum: np.ndarray = np.zeros(N_BINS, dtype=np.float64)
        self.reset()

    def reset(self) -> None:
        self._t.fill(0.0)
        self._x.fill(LO_DB)
        self._hist.fill(0.0)
        self._w = 0                 # next write index
        self._n = 0                 # entries written so far (absolute count)
        self._next = 0              # absolute index of the next entry to reach the speakers
        self._prev = None           # arrival time of the previous tick

    def update(self, now: float, dt: float, rises: Sequence[float], signals: Any) -> None:
        """One tick. `rises`: the rise of each band this tick (the analyzer's `dE`)."""
        flux = 0.0
        for b in range(min(N_LOW, len(rises))):
            flux += float(rises[b])
        x = 10.0 * math.log10(flux + 1e-6)
        cap, w = self._cap, self._w
        self._t[w] = now
        self._x[w] = x
        self._w = (w + 1) % cap
        self._n += 1
        held = x
        j = self._n - 2
        while j >= max(0, self._n - cap) and now - self._t[j % cap] < HOLD_S:
            held = max(held, self._x[j % cap])
            j -= 1
        step = dt if self._prev is None else max(0.0, now - self._prev)
        self._prev = now
        if step > 0.0:
            self._hist *= math.exp(-step / FORGET_S)
        k = int((held - LO_DB) / BIN_DB)
        self._hist[min(N_BINS - 1, max(0, k))] += 1.0
        if self._next < self._n - cap + WIN + 1:            # ticks faster than planned: skip the oldest
            self._next = self._n - cap + WIN + 1

        value = None
        # the entries closest to look-ahead old, once the WIN entries after them are known
        while self._next < self._n - WIN and now - self._t[self._next % cap] >= self.lookahead_seconds - 0.5 * dt:
            value = self._value(self._next)
            self._next += 1
        if value is not None and signals is not None:
            signals.beat_strength = value

    def _value(self, a: int) -> float:
        """Value of the entry with absolute index a."""
        cap, X = self._cap, self._x
        m = X[a % cap]
        for j in range(max(0, a - WIN, self._n - cap), a + WIN + 1):
            m = max(m, X[j % cap])
        np.cumsum(self._hist, out=self._cum)
        total = self._cum[N_BINS - 1]
        if total <= 0.0:
            return 0.0
        i = int(np.searchsorted(self._cum, REF_Q / 100.0 * total))
        ref = LO_DB + BIN_DB * (i + 0.5)
        return min(1.0, max(0.0, (m - ref - FLOOR_DB) / (FULL_DB - FLOOR_DB)))
