"""
core/Moment.py - Is the music calm, normal or strong now, for a person who listens to it?

One fixed limit does not work: 10 of 12 songs of the owner had almost no strong moment with one (2027-01-01). So the last
8 seconds are compared with the last 3 minutes of music: calm is below the lowest 30 %, strong above the highest 30 %, and at
least MARGIN away from the middle, so that a steady song stays normal. It then has to come back by BACK to leave.

Nothing is allocated between two samples. A sample is taken every half second.
"""
import numpy as np

SAMPLE_S = 0.5
SHORT, LONG, FIRST = 16, 360, 40        # samples: 8 seconds, 3 minutes, and 20 seconds before the first answer
LOW, HIGH = 0.3, 0.7
MARGIN, BACK = 0.04, 0.02


class Moment:
    """`now` is -1 (calm), 0 (normal) or 1 (strong)."""

    def __init__(self) -> None:
        self.now = 0
        self._sum = self._time = 0.0
        self._short, self._long = np.zeros(SHORT), np.zeros(LONG)
        self._count = 0

    @property
    def known(self) -> bool:
        """False until it has heard enough to compare with."""
        return self._count >= FIRST

    def advance(self, dt: float, energy: float, silent: bool = False) -> None:
        """`energy` of this frame, 0 to 1. Silence between two songs does not count."""
        if silent:
            return
        self._sum += energy * dt
        self._time += dt
        if self._time >= SAMPLE_S:
            self._sample(self._sum / self._time)
            self._sum = self._time = 0.0

    def _sample(self, value: float) -> None:
        self._short[self._count % SHORT] = value
        level = float(self._short[:self._count + 1].mean())
        self._long[self._count % LONG] = level
        self._count += 1
        if not self.known:
            return
        low, middle, high = np.quantile(self._long[:self._count], (LOW, 0.5, HIGH))
        low, high = min(low, middle - MARGIN), max(high, middle + MARGIN)
        if self.now == 0:
            self.now = -1 if level < low else 1 if level > high else 0
        elif (level > low + BACK) if self.now < 0 else (level < high - BACK):
            self.now = 0
