"""Candles: eleven candles are lit one by one from the left, burn, then a draught blows them out.

Lead: level (speed of the story). A Christmas mode.
"""
from modes.Christmas_mode_base import ChristmasMode, ease, math, np

ORDER = ("h00", "v1", "h10", "h11", "v2", "h20", "v3", "h31", "h32", "h30", "v4")       # from the left
LIGHT_EVERY_S, BURN_S, BLOW_EVERY_S, SMOKE_S = 0.8, 9.0, 0.3, 2.5
WAX, WAX_LIT = (45.0, 0.0, 0.0), (190.0, 0.0, 0.0)
ORANGE, YELLOW, EMBER = (255.0, 75.0, 0.0), (255.0, 180.0, 25.0), (255.0, 40.0, 0.0)
CANDLE, FLAME = 0.72, 15.0             # height of a candle on a pillar (share of it); LEDs of its flame


class Candles_mode(ChristmasMode):
    """Candles. Lead: level (speed)."""

    def bound(self) -> None:
        self.rank = ORDER.index(self.seg) if self.seg in ORDER else 0
        self.off = self.segment_phase_offset * 40.0
        self.blow_at = LIGHT_EVERY_S * len(ORDER) + BURN_S + BLOW_EVERY_S * self.rank
        self.cycle = LIGHT_EVERY_S * len(ORDER) + BURN_S + BLOW_EVERY_S * len(ORDER) + SMOKE_S
        self.wick = CANDLE * self.n if self.pillar else 0.5 * (self.n - 1)

    def paint(self) -> None:
        now = self.t % self.cycle
        lit, left = now - LIGHT_EVERY_S * self.rank - 0.5, self.blow_at - now
        if self.pillar:
            self.band(self.i, -2.0, self.wick, WAX)
        else:
            self.blob(self.i, self.wick, 3.0, WAX)
        if lit <= 0.0:
            return
        if left <= 0.0:                                        # blown out: the wick glows for a moment
            self.blob(self.i, self.wick, 2.0, EMBER, math.exp(2.0 * left))
            return
        burn = ease(lit * 2.0)
        wind = max(0.0, 1.0 - left / 1.2)                      # the draught arrives
        t = self.t + self.off
        dance = (0.07 * math.sin(2.1 * t) + 0.05 * math.sin(5.3 * t + 1.0) + 0.03 * math.sin(11.0 * t)
                 + wind * 0.25 * math.sin(13.0 * t))
        size = burn * max(0.15, 1.0 - 0.5 * wind + dance) * (1.0 + 0.6 * math.exp(-5.0 * lit))      # flares as it catches
        if self.pillar:
            np.subtract(self.i, self.wick, out=self.g)         # the wax glows under the flame
            np.multiply(self.g, 1.0 / (0.5 * self.n), out=self.g)
            np.add(self.g, 1.0, out=self.g)
            np.less(self.i, self.wick, out=self._inv[:, 0])
            np.multiply(self.g, self._inv[:, 0], out=self.g)
            self.over(WAX_LIT, burn * (0.85 + dance))
            self.band(self.i, self.wick, self.wick + 2.2 * FLAME * size, ORANGE)
            self.band(self.i, self.wick + 2.0, self.wick + 1.3 * FLAME * size, YELLOW)
        else:
            reach = max(4.0, 0.42 * self.n * size)             # a flame and the light around it
            np.divide(self.mid, -reach, out=self.g)
            np.add(self.g, 1.0, out=self.g)
            np.clip(self.g, 0.0, 1.0, out=self.g)
            np.multiply(self.g, self.g, out=self.g)
            self.over(ORANGE, 0.9)
            self.blob(self.i, self.wick, 0.4 * FLAME * size, YELLOW)
