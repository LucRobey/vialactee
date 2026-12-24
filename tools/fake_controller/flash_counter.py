"""Counts flashes the way the WCAG 2 "three flashes" rule does.

A flash is a pair of opposite changes (up then down, or down then up) of at
least 10% of full brightness, where the darker side is below 80%.

WCAG weighs the colours by how bright they look, so a full blue strobe would
almost not count. Each colour is watched on its own here instead: a blue
strobe, or red swapping with blue, counts like a white one. This can only
count more flashes than WCAG, never fewer.
"""
from collections import deque

import numpy as np

SMALLEST_CHANGE = 25.5   # 10% of 255
BRIGHT = 204             # 80% of 255: above it, changes do not count
WINDOW_S = 1.0


class FlashCounter:
    """Follows the lamps of one universe."""

    def __init__(self, lamps, channels):
        self.lamps = lamps
        self.channels = channels
        size = lamps * channels
        self._low = None
        self._high = None
        self._direction = np.zeros(size, dtype=np.int8)
        self._changes = np.zeros(size, dtype=np.int32)
        self._recent = deque()

    def show(self, values, now):
        """The lamps now show these values (one number per colour, 0 to 255)."""
        values = np.asarray(values, dtype=np.float32)
        if self._low is None:
            self._low = values.copy()
            self._high = values.copy()
            return
        self._forget(now)
        # The lowest and highest value since the last counted change.
        np.minimum(self._low, values, out=self._low)
        np.maximum(self._high, values, out=self._high)
        rise = ((self._direction <= 0) & (self._low < BRIGHT)
                & (values - self._low >= SMALLEST_CHANGE))
        fall = ((self._direction >= 0) & (values < BRIGHT)
                & (self._high - values >= SMALLEST_CHANGE) & ~rise)
        changed = rise | fall
        if changed.any():
            self._direction[rise] = 1
            self._direction[fall] = -1
            self._low[changed] = values[changed]
            self._high[changed] = values[changed]
            self._changes += changed
            self._recent.append((now, changed))

    def per_lamp(self, now):
        """Flashes of each lamp during the last second."""
        self._forget(now)
        flashes = self._changes // 2
        return flashes.reshape(self.lamps, self.channels).max(axis=1)

    def _forget(self, now):
        while self._recent and self._recent[0][0] <= now - WINDOW_S:
            self._changes -= self._recent.popleft()[1]


def flashes_of_share(per_lamp, share):
    """The number of flashes that at least this share of the lamps reached."""
    if not len(per_lamp):
        return 0
    rank = max(1, int(np.ceil(len(per_lamp) * share)))
    return int(np.partition(per_lamp, -rank)[-rank])
