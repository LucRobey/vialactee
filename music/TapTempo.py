"""
music/TapTempo.py - The Tap key: someone presses it in time with the music when the guessed beat is wrong.

Used by music/LiveBeatPlanner.py (live sound only). From the fourth press on, a line is fitted through the presses:
its slope is the beat period, its position says where the beats fall. A hand is never exact and a tapped tempo alone
drifts off the music within a minute, so the beats heard near the tapped ones keep pulling them (`follow`); beats
heard elsewhere are ignored, since the person has just said that the guess was wrong.

The tapped beat stays until `release` (the Auto key), a new series of presses, or a silence.
Times are seconds on the clock of the Listener (time.time()), when the sound was heard in the room.
"""
from __future__ import annotations

from typing import Any, Dict

import numpy as np

MIN_TAPS: int = 4             # presses before the tapped beat is used
MAX_TAPS: int = 16            # only the last ones count
RESTART_S: float = 2.0        # a longer wait between two presses starts a new series
BOUNCE_S: float = 0.2         # two presses closer than this are one (300 beats a minute)
PERIOD_LO, PERIOD_HI = 0.25, 1.5    # 240 to 40 beats a minute, as the planner
NEAR: float = 0.2             # a beat heard within this share of a period is the tapped one
PULL: float = 0.15            # share of the gap closed each time
PULL_PERIOD: float = 0.1
PERIOD_NEAR: float = 0.04     # and the period follows only when it differs by less than this
NUDGE: float = 0.1            # the same pulls when only the sounds near the tapped beats are known, not the beats
NUDGE_PERIOD: float = 0.01


class TapTempo:
    """Period and position of the beats someone taps."""

    def __init__(self) -> None:
        self._t = np.zeros(MAX_TAPS)
        self.release()

    def release(self) -> None:
        """Forget the presses: the guessed beat is used again."""
        self.count = 0
        self.active = False
        self.base = 0.0           # a beat, in seconds
        self.period = 0.5

    def status(self) -> Dict[str, Any]:
        """The presses that count, whether the tapped beat is in use, and its tempo."""
        return {"taps": self.count, "active": self.active, "bpm": round(60.0 / self.period, 1) if self.active else None}

    def press(self, now: float) -> None:
        """One press of the Tap key."""
        if self.count and 0.0 <= now - self._t[self.count - 1] < BOUNCE_S:
            return
        if self.count and not 0.0 <= now - self._t[self.count - 1] <= RESTART_S:
            self.count = 0                                 # the beat in use stays until the new series is long enough
        if self.count == MAX_TAPS:
            self._t[:-1] = self._t[1:]
            self.count -= 1
        self._t[self.count] = now
        self.count += 1
        if self.count >= MIN_TAPS:
            n = self.count
            i = np.arange(n) - (n - 1) / 2.0
            t = self._t[:n] - now
            period = float(np.dot(i, t) / np.dot(i, i))
            if PERIOD_LO <= period <= PERIOD_HI:
                self.period = period
                self.base = now + float(t.mean()) + period * (n - 1) / 2.0
                self.active = True

    def follow(self, base: float, period: float) -> bool:
        """Pull the tapped beats toward the ones heard. False, and nothing done, when those are other beats."""
        off = ((base - self.base) / self.period + 0.5) % 1.0 - 0.5
        if abs(off) >= NEAR or abs(period / self.period - 1.0) >= PERIOD_NEAR:
            return False
        self.base += round((base - self.base) / self.period) * self.period + PULL * off * self.period
        self.period += PULL_PERIOD * (period - self.period)
        return True

    def nudge(self, late: float) -> None:
        """Pull the tapped beats toward sounds that come `late` seconds after them."""
        self.base += NUDGE * late
        self.period += NUDGE_PERIOD * late
