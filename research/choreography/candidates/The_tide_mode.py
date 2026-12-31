"""
research/choreography/candidates/The_tide_mode.py - the room is full of light like water.
Lead: level
Secondary: transient

One water line, at the same height everywhere. While the band plays it moves between a third and the top with the
loudness. When the kick leaves, the water drains to the floor over 8 seconds and a deep glow stays there, breathing
with the instruments. When the kick returns it floods back in 0.4 s, with one white crest.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    breakdown    fallback: no kick for 4 s
    band_sub, drums_level   live only: say sooner than breakdown that the kick has left or returned (kit.Floor)
    loudness     fallback: the energy
    kick         fallback: every other trusted beat
    other_level  fallback: the middle of the spectrum

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
import math

import numpy as np

from research.choreography.kit import WHITE, AutoRange, Hold, KitMode, follow

DEEP = np.array([0.0, 45.0, 255.0])       # water is always water: the palette of a break can be white
SURFACE = np.array([0.0, 220.0, 255.0])
FLOOR_LINE: float = 0.10
DRAIN_S: float = 8.0


class The_tide_mode(KitMode):
    """The Tide: drains in a break, floods on the return. Lead: level. Secondary: transient."""

    IS_GLOBAL: bool = True
    LEAD: str = "level"
    SECONDARY: tuple = ("transient",)

    def setup(self) -> None:
        self._range = AutoRange(20.0, 0.2)
        self._loud = 0.5
        self._line = 0.5
        self._crest = 0.0
        self._glow = 0.0
        self._away = Hold(0.2, 0.0)
        self._drained = False
        self._wave = 7.0 * self.spatial.x_norm
        self._height = np.zeros_like(self.alt)
        self._sway = np.zeros_like(self.alt)

    def draw(self, dt: float) -> None:
        ears = self.ears
        away = self._away(ears.breakdown, dt)
        self._loud = follow(self._loud, self._range(ears.level("loudness"), dt), 0.6, 1.5, dt)
        self._glow = follow(self._glow, ears.level("other_level", "mid"), 0.4, 0.8, dt)
        full = 0.35 + 0.68 * self._loud
        if away:
            self._line = max(FLOOR_LINE, self._line - dt * 0.95 / DRAIN_S)
            self._drained = self._drained or self._line < 0.3
        else:
            if self._drained:
                self._crest, self._drained = 1.0, False
            speed = 0.12 if self._crest > 0.05 else 0.5
            self._line = follow(self._line, full, speed, 0.9, dt)
        self._crest *= math.exp(-dt / 0.5)
        np.add(self._wave, 1.3 * self.t, out=self._sway)             # a slow swell, so that the line is never ruled
        np.sin(self._sway, out=self._sway)
        np.multiply(self._sway, 0.012, out=self._sway)
        np.add(self.alt, self._sway, out=self._height)
        low = max(0.0, 1.0 - self._line / 0.3)                       # how drained the room is
        self.bar(self._height, -0.1, self._line, DEEP, 0.42 + 0.45 * low * (0.4 + 0.6 * self._glow), 0.05)
        self.bar(self._height, self._line - 0.16, self._line, SURFACE, 0.7, 0.1)
        self.spot(self._height, self._line - 0.02, 0.05, WHITE, 0.95 * self._crest)
