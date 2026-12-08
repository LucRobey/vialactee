"""
music/LowAttackShare.py - How much of the low end is attack rather than held notes, around a past instant.

Promoted from the music lab on 2026-12-08 with the owner's approval (run 2026-12-08_no_beat_pulse, M11,
research/scoreboard/runs/2026-12-08_no_beat_pulse/PROPOSAL.md). Used by music/BandKickSignals.py as a second reason
to say "no beat": a stretch without kicks where the judge is still sure of a tempo (a regular piano or pad intro)
has a low end that holds its level and barely rises.

    level(t) = E_0 + E_1 + E_2                                   the three lowest bands (about 20 Hz to 130 Hz)
    rise(t)  = sum over those bands of max(0, E_b(t) - E_b(t - 1 tick))
    share(T) = mean rise over [T - 1 s, T + 1 s] / mean level over [T - 1 s, T + 1 s]

Drums hit the low end and die away, so the share is high; held bass, piano or pad notes keep their level, so it is
low. Both parts scale with the input, so the share does not depend on the volume.

Real-time (AXIOM-02): one ring of fixed size created in __init__, two running sums, scalar maths per tick. The
instants asked for only move forward (the caller asks about the instant half a look-ahead ago, every tick).
"""
from __future__ import annotations

from typing import Sequence

import numpy as np

ATTACK_LOW_BANDS: int = 3           # the three lowest bands (about 20 Hz to 130 Hz)
ATTACK_HALF_WINDOW_S: float = 1.0   # the share is measured from 1 s before to 1 s after the instant


class LowAttackShare:
    """Keeps the rise and the level of the lowest bands per tick; gives their ratio around an instant."""

    def __init__(self, capacity: int) -> None:
        self._cap: int = int(capacity)
        self._t: np.ndarray = np.zeros(self._cap, dtype=np.float64)       # tick time
        self._rise: np.ndarray = np.zeros(self._cap, dtype=np.float64)    # rise of the lowest bands on the tick
        self._level: np.ndarray = np.zeros(self._cap, dtype=np.float64)   # level of the lowest bands on the tick
        self._prev: np.ndarray = np.zeros(ATTACK_LOW_BANDS, dtype=np.float64)   # level of each lowest band one tick ago
        self.reset()

    def reset(self) -> None:
        self._t.fill(0.0); self._rise.fill(0.0); self._level.fill(0.0); self._prev.fill(0.0)
        self._w = 0                    # next write position
        self._n = 0                    # ticks written so far (all time)
        self._lo = self._hi = 0        # the window holds ticks [lo, hi) (all-time counts)
        self._sum_rise = self._sum_level = 0.0

    def push(self, now: float, bands: Sequence[float]) -> None:
        """Record one tick of the spectrum bands."""
        level = rise = 0.0
        for b in range(min(ATTACK_LOW_BANDS, len(bands))):
            v = float(bands[b])
            level += v
            rise += max(0.0, v - self._prev[b])
            self._prev[b] = v
        w = self._w
        self._t[w] = now; self._rise[w] = rise; self._level[w] = level
        self._w = (w + 1) % self._cap
        self._n += 1

    def share(self, instant: float, dt: float) -> float:
        """Mean rise over mean level of the ticks within ATTACK_HALF_WINDOW_S of `instant` (1.0 when none)."""
        cap, tol = self._cap, 0.5 * dt
        oldest = self._n - cap + 1                       # the oldest tick still in the ring
        if self._lo < oldest:                            # (only if ticks came much faster than planned)
            self._lo = self._hi = oldest
            self._sum_rise = self._sum_level = 0.0
        while self._hi < self._n and self._t[self._hi % cap] <= instant + ATTACK_HALF_WINDOW_S + tol:
            i = self._hi % cap
            self._sum_rise += self._rise[i]; self._sum_level += self._level[i]
            self._hi += 1
        while self._lo < self._hi and self._t[self._lo % cap] < instant - ATTACK_HALF_WINDOW_S - tol:
            i = self._lo % cap
            self._sum_rise -= self._rise[i]; self._sum_level -= self._level[i]
            self._lo += 1
        if self._hi == self._lo:
            return 1.0
        return max(0.0, self._sum_rise) / (max(0.0, self._sum_level) + 1e-6)
