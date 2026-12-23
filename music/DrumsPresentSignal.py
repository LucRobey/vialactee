"""
music/DrumsPresentSignal.py - The truth-mirrored signal `drums_present`: are drums playing, yes or no?

Promoted from the music lab on 2026-12-23 with the owner's approval
(research/scoreboard/runs/2026-12-23_drums_present_kick_runs/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main
analyzer) and by every model built on it, which call `update()` once per tick after BandKickSignals, LoudnessSignal and
DrumsLevelSignal.

    drums_present   true / false; None until the first audio has reached the speakers

How: in the seven songs the owner checked, the drums play exactly when the kick does. With s the instant the speakers play and
L the look-ahead (0 = real time), from the kicks confirmed by music/BandKickSignals.py and the level heard by
music/DrumsLevelSignal.py:

    a kick counts when another one falls within NEAR_S of it
    before = last such kick at or before s        after = next such kick already heard, or s + L when there is none
    level  = mean of the drums level over WINDOW_S, centred on s, or the last WINDOW_S when the future is not known
    drums_present = (after - before < GAP_S)  and  (level > LEVEL)  and  not no_beat

- on the check songs it reports drums 8.5% of the time when there are none, and misses 6.2% of them;
- it hears drums through their kick: a passage with hi-hats alone reads as no drums;
- it uses the look-ahead. Without it a replay gives 18.8% and 4.4%, about one second late.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

from typing import Any

import numpy as np

GAP_S: float = 2.0
NEAR_S: float = 2.0
WINDOW_S: float = 2.0
LEVEL: float = 0.15
KEEP: int = 512              # kicks remembered


class DrumsPresentSignal:
    """Marks each confirmed kick lonely or not, follows the mean drums level, writes `drums_present` for what the speakers play."""

    def __init__(self, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        self._t: np.ndarray = np.zeros(KEEP)                         # kicks
        self._ok: np.ndarray = np.zeros(KEEP, dtype=bool)            # ...with another one near
        self._cap: int = int((self.lookahead_seconds + WINDOW_S) * 60 * 1.5) + 16
        self._time: np.ndarray = np.zeros(self._cap)
        self._level: np.ndarray = np.zeros(self._cap)
        self.reset()

    def reset(self) -> None:
        for a in (self._t, self._time, self._level):
            a.fill(0.0)
        self._ok.fill(False)
        self._n = self._next = 0
        self._before = -1e9
        self._w = self._head = self._tail = 0                        # levels written, added to the sum, taken off it
        self._sum = 0.0

    def _mean_level(self, now: float, s: float, value: float) -> float:
        cap = self._cap
        self._time[self._w % cap], self._level[self._w % cap] = now, value
        self._w += 1
        end = min(s + 0.5 * WINDOW_S, now)
        while self._head < self._w and self._time[self._head % cap] <= end:
            self._sum += float(self._level[self._head % cap])
            self._head += 1
        while self._tail < self._head and self._time[self._tail % cap] <= end - WINDOW_S:
            self._sum -= float(self._level[self._tail % cap])
            self._tail += 1
        return self._sum / max(1, self._head - self._tail)

    def update(self, now: float, dt: float, kicks: Any, level: float, signals: Any) -> None:
        while self._n < kicks.kick_count:
            t, i = kicks.kick_time(self._n), self._n
            near = i > 0 and t - self._t[(i - 1) % KEEP] <= NEAR_S
            if near:
                self._ok[(i - 1) % KEEP] = True
            self._t[i % KEEP], self._ok[i % KEEP] = t, near
            self._n = i + 1
        s = now - self.lookahead_seconds + 0.5 * min(max(dt, 0.0), 0.05)
        while self._next < self._n and self._t[self._next % KEEP] <= s:
            if self._ok[self._next % KEEP]:
                self._before = float(self._t[self._next % KEEP])
            self._next += 1
        mean = self._mean_level(now, s, level)
        if signals.loudness is None:                                 # the music has not reached the speakers yet
            return
        after = s + self.lookahead_seconds
        for i in range(self._next, self._n):
            if self._ok[i % KEEP]:
                after = float(self._t[i % KEEP])
                break
        signals.drums_present = bool(after - self._before < GAP_S and mean > LEVEL and not signals.no_beat)
