"""Santa's Sleigh: Rudolph's red nose leads the sleigh across the top of the room; at each pillar a gift falls and
bounces onto the pile, until the piles are so high that all the gifts burst into sparkles.

Lead: level (speed). A Christmas mode (theme "christmas" in config/modes.json).
"""
from modes.Christmas_mode_base import (BLUE, GOLD, GREEN, MAGENTA, RED, WHITE, ICE, ChristmasMode,
                                                         bounce, ease, math, np)

FLIGHT_S, SPEED, START = 8.0, 80.0, -20.0          # one pass; room units a second; where the nose starts
GIFT, RIBBON = 28.0, 2.5                           # LEDs of a gift with its gap
PILES = 3                                          # gifts in a full pile
GRAVITY = 320.0                                    # LEDs a second, a second
BURST_S = 3.5
PILLAR_X = {"v1": 205.0, "v2": 292.0, "v3": 383.0, "v4": 431.0}
PAPER = (RED, GREEN, BLUE, MAGENTA)


def _sleigh() -> np.ndarray:
    """Colours from the nose backwards: red nose, four reindeer, the sleigh, then gold dust."""
    rows = [RED] * 5
    for _ in range(4):
        rows += [(0, 0, 0)] * 2 + [(200, 90, 0)] * 5
    rows += [(60, 40, 0)] * 3 + [RED] * 12 + [WHITE] * 2
    dust = [tuple(c * (1 - k / 60) ** 2 * (1.0 if k % 3 else 0.15) for c in GOLD) for k in range(60)]
    return np.array([(0, 0, 0)] + rows + dust + [(0, 0, 0)], dtype=np.float64)


class Santa_sleigh_mode(ChristmasMode):
    """Santa's Sleigh. Lead: level (speed)."""

    def bound(self) -> None:
        self.sleigh = _sleigh()
        self.sky = np.where((self.y <= 35.0) | (self.seg == "h11"), self.x, 1e6)
        self.row = np.zeros(self.n, dtype=np.intp)
        self.drop_at = (PILLAR_X.get(self.seg, 0.0) - START + 25.0) / SPEED     # when the sleigh itself is above
        self.cycle = FLIGHT_S * PILES + BURST_S

    def _gift(self, foot: float, k: int, gain: float = 1.0) -> None:
        top = foot + GIFT - 3.0
        self.band(self.i, foot, top, PAPER[k % len(PAPER)], gain)
        self.blob(self.i, 0.5 * (foot + top), RIBBON, GOLD, gain)

    def paint(self) -> None:
        now = self.t % self.cycle
        flight = int(now // FLIGHT_S)
        burst = now - FLIGHT_S * PILES
        if not self.pillar:
            self.stars(ICE, share=0.08, gain=0.8)
        if burst < 0.0:
            since = now - flight * FLIGHT_S
            if self.pillar:
                for k in range(flight):
                    self._gift(k * GIFT, k)
                age = since - self.drop_at
                if age > 0.0:                                   # this flight's gift: fall, land, bounce
                    fall = max(0.0, self.n - flight * GIFT)
                    fall_s = math.sqrt(2.0 * fall / GRAVITY)
                    up = fall - 0.5 * GRAVITY * age * age if age < fall_s else bounce(age - fall_s, fall, fall_s)
                    self._gift(flight * GIFT + up, flight)
            np.subtract(START + since * SPEED, self.sky, out=self.g)
            np.clip(self.g, 0, len(self.sleigh) - 1, out=self.g)
            self.row[:] = self.g
            np.take(self.sleigh, self.row, axis=0, out=self._tmp, mode="clip")
            np.maximum(self.out, self._tmp, out=self.out)
        elif self.pillar:                                       # the gifts melt into sparkles that fly up
            u = burst / BURST_S
            for k in range(PILES):
                self._gift(k * GIFT, k, 1.0 - ease(u * 2.0))
            np.add(self.noise, burst * 1.3, out=self.g)
            np.mod(self.g, 1.0, out=self.g)
            np.subtract(self.g, 0.78, out=self.g)
            np.multiply(self.g, 5.0, out=self.g)
            self.over(GOLD, ease(u * 3.0) * (1.0 - ease(u * 2.0 - 1.0)))
