"""Shared base of the Christmas modes: a clock, room coordinates and a few paint brushes.

These modes tell a small story in a loop instead of following the music (the owner's wish, 2026-12-11: "don't focus
too much on the synchronisation with music, I want something fun"). The only thing they hear is the loudness: the
story runs a little faster when the music is loud, and the light fades out in silence.

Every segment has its own copy of a mode and none of them talk to each other. They agree because they count the
same time and draw the same random numbers (`self.dice`, same seed everywhere). A transition may start the segments
one after the other, so on its first frame a mode plays the time it missed since start() at once.

A mode implements paint() (draw into self.out with the brushes), and optionally bound() (geometry known), reset()
(story restarts) and tick(dt) (story moves on). No array is created after bound().
"""
import math
import random
import time
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from modes.Mode import Mode
from utils.global_mode import ROOM_MAX_X, ROOM_MAX_Y, SegmentSpatialProfile

RED, GREEN, GOLD = (255.0, 0.0, 0.0), (0.0, 220.0, 20.0), (255.0, 170.0, 0.0)
BLUE, WHITE, ICE, MAGENTA, WARM = (0.0, 90.0, 255.0), (255.0,) * 3, (120.0, 200.0, 255.0), (255.0, 0.0, 130.0), (255.0, 120.0, 10.0)
BULBS = (RED, GOLD, GREEN, BLUE)
PITCH, LIT = 8, 5                   # fairy lights: one bulb every 8 LEDs, 5 of them lit
FADE_AFTER_S = 0.6                  # silence shorter than this is a gap between notes
LATE_S, LATE_MAX_S = 0.15, 12.0      # a first frame this long after start() belongs to a staggered transition


class ChristmasMode(Mode):
    ABSTRACT = True
    IS_GLOBAL = True
    LEAD = "level"
    SECONDARY: tuple = ()

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any, indexes: List[int],
                 rgb_list: np.ndarray, infos: Dict[str, Any]) -> None:
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)
        self.spatial = SegmentSpatialProfile(segment_name=segment_name, nb_of_leds=self.nb_of_leds,
                                             tags=infos.get("tags", ()), orientation=infos.get("orientation"))
        self._bind()
        self._restart()

    def bind_segment_geometry(self, seg_id: Optional[str] = None, orientation: Optional[str] = None,
                              tags: Sequence[str] = (), coords_array: Optional[np.ndarray] = None) -> None:
        self.spatial.bind(seg_id, orientation, tags, coords_array)
        self._bind()
        self._restart()

    def start(self) -> None:
        super().start()
        self._restart()
        self._started = time.monotonic()

    def _bind(self) -> None:
        n = self.n = max(1, self.nb_of_leds)
        sp = self.spatial
        self.seg = sp.seg_id
        self.pillar = sp.role == "pillar"
        self.x, self.y = sp.x_norm * ROOM_MAX_X, sp.y_norm * ROOM_MAX_Y       # room units, y = 0 at the top
        self.i = np.arange(n, dtype=np.float64)                               # on a pillar: LEDs above its foot
        self.mid = np.abs(self.i - (n - 1) / 2.0)                             # LEDs from the middle
        self.out = np.zeros((n, 3))
        self.g2 = np.zeros((n, 1))
        self.g = self.g2[:, 0]
        self._inv = np.zeros((n, 1))
        self._tmp = np.zeros((n, 3))
        self._rgb = np.zeros(3)
        mix = np.random.RandomState(int(self.segment_phase_offset * 1000))
        self.noise = mix.random_sample(n)
        bulb = np.arange(n) // PITCH
        self.bulb_on = ((np.arange(n) % PITCH) < LIT).astype(np.float64)
        self.bulb_rgb = np.array(BULBS)[bulb % len(BULBS)] * self.bulb_on[:, None]
        self.bulb_phase = mix.random_sample(int(bulb[-1]) + 1)[bulb] * 6.283
        self.bound()

    def _restart(self) -> None:
        self.t = 0.0
        self.dice = random.Random(25)
        self._quiet = 0.0
        self._seen = 1.0
        self._started: Optional[float] = None
        self.reset()

    # -- for the modes ------------------------------------------------------------------------------------
    def bound(self) -> None:
        pass

    def reset(self) -> None:
        pass

    def tick(self, dt: float) -> None:
        pass

    def paint(self) -> None:
        pass

    # -- brushes --------------------------------------------------------------------------------------------
    def over(self, color: Sequence[float], gain: float = 1.0) -> None:
        """Paint `color` where self.g is (0..1), covering what is there."""
        np.clip(self.g, 0.0, 1.0, out=self.g)
        if gain != 1.0:
            np.multiply(self.g, gain, out=self.g)
        np.subtract(1.0, self.g2, out=self._inv)
        np.multiply(self.out, self._inv, out=self.out)
        self._rgb[:] = color
        np.multiply(self.g2, self._rgb, out=self._tmp)
        np.add(self.out, self._tmp, out=self.out)

    def blob(self, coord: np.ndarray, pos: float, half: float, color: Sequence[float], gain: float = 1.0) -> None:
        """A solid spot around `pos` along `coord`, with soft ends."""
        np.subtract(coord, pos, out=self.g)
        np.abs(self.g, out=self.g)
        np.subtract(half + 0.5, self.g, out=self.g)
        self.over(color, gain)

    def band(self, coord: np.ndarray, lo: float, hi: float, color: Sequence[float], gain: float = 1.0) -> None:
        if hi > lo:
            self.blob(coord, 0.5 * (lo + hi), 0.5 * (hi - lo), color, gain)

    def twinkle(self, rate: float = 2.0, low: float = 0.35) -> None:
        """self.g = how bright each fairy bulb is now."""
        np.add(self.bulb_phase, self.t * rate, out=self.g)
        np.sin(self.g, out=self.g)
        np.multiply(self.g, 0.5 * (1.0 - low), out=self.g)
        np.add(self.g, 0.5 * (1.0 + low), out=self.g)

    def fairy(self, gain: float = 1.0, rate: float = 2.0) -> None:
        """Twinkling fairy lights, added under nothing: call it first."""
        self.twinkle(rate)
        np.multiply(self.bulb_rgb, self.g2, out=self._tmp)
        np.multiply(self._tmp, gain, out=self._tmp)
        np.maximum(self.out, self._tmp, out=self.out)

    def stars(self, color: Sequence[float], share: float = 0.06, gain: float = 1.0, rate: float = 1.5) -> None:
        """Single LEDs that breathe, a fixed `share` of them."""
        np.multiply(self.noise, 6.283 * 37.0, out=self.g)
        np.add(self.g, self.t * rate, out=self.g)
        np.sin(self.g, out=self.g)
        np.maximum(self.g, 0.0, out=self.g)
        np.less(self.noise, share, out=self._inv[:, 0])
        np.multiply(self.g, self._inv[:, 0], out=self.g)
        self.over(color, gain)

    def _catch_up(self, step: float) -> None:
        """First frame after start(): play what the other segments have already shown (a staggered transition)."""
        late = time.monotonic() - self._started
        self._started = None
        if not LATE_S < late < LATE_MAX_S:
            return
        for _ in range(int(late / max(self.dt, 1e-3))):
            self.t += step
            self.tick(step)

    # -- one frame ------------------------------------------------------------------------------------------
    def run(self) -> None:
        if self.nb_of_leds <= 0:
            return
        dt = min(0.1, self.dt)
        ctx = getattr(self.listener, "context", None)
        silent = ctx is not None and getattr(ctx, "is_silent", False) is True
        self._quiet = self._quiet + dt if silent else 0.0
        self._seen += self.alpha(4.0) * ((0.0 if self._quiet > FADE_AFTER_S else 1.0) - self._seen)
        energy = getattr(ctx, "energy", 0.5) if ctx is not None else 0.5
        step = dt * (0.8 + 0.4 * max(0.0, min(1.0, float(energy))))
        if self._started is not None:
            self._catch_up(step)
        self.t += step
        self.tick(step)
        self.out.fill(0.0)
        self.paint()
        np.multiply(self.out, self._seen * self.transition_scale, out=self.out)
        np.clip(self.out, 0.0, 255.0, out=self.out)
        np.copyto(self.rgb_list, self.out, casting="unsafe")


def ease(x: float) -> float:
    """0..1 -> 0..1, slow at both ends."""
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def bounce(age: float, height: float, drop_s: float) -> float:
    """Height above the ground of a thing that lands at age 0 and bounces twice, smaller each time."""
    if age < 0.0:
        return 0.0
    for k in range(2):
        hop = drop_s * 0.6 * 0.5 ** k
        if age < hop:
            u = age / hop
            return height * 0.25 ** (k + 1) * 4.0 * u * (1.0 - u)
        age -= hop
    return 0.0


__all__ = ["ChristmasMode", "ease", "bounce", "math", "np", "RED", "GREEN", "GOLD", "BLUE", "WHITE", "ICE", "MAGENTA", "WARM", "BULBS"]
