"""Christmas Stars: Shining Stars in red, green and white. Every note lights stars: red for the bass, green for the
middle, white for the treble.

Lead: transient (a note lights the stars). Secondary: spectrum (which notes, so which colour). A Christmas mode.

A group of bands is hit when its strongest flux reaches HIT_SHARE of its own recent peak, at most once every
HIT_GAP_S. When nothing has been hit for a while, a star lights now and then.
"""
import random
import zlib

from modes.Christmas_mode_base import ChristmasMode, math, np

GREEN, RED, WHITE = (0.0, 230.0, 20.0), (255.0, 0.0, 0.0), (255.0, 255.0, 255.0)
# colour, LEDs lit on each side of the star, LEDs between two stars
KINDS = ((RED, 2, 52), (GREEN, 2, 44), (WHITE, 1, 36))
HIT_SHARE, HIT_FLOOR, PEAK_DECAY_HZ = 0.5, 1.0, 0.15
HIT_GAP_S = 0.34
FADE_S, ALONE_S = 0.35, 0.6


class Christmas_stars_mode(ChristmasMode):
    """Christmas Stars. Lead: transient (notes). Secondary: spectrum (red bass, green middle, white treble)."""

    LEAD = "transient"
    SECONDARY: tuple = ("spectrum",)

    def bound(self) -> None:
        self.glow = np.zeros((self.n, 3))

    def reset(self) -> None:
        self.glow.fill(0.0)
        self.luck = random.Random(zlib.crc32(self.seg.encode()))        # each segment has its own sky
        self.peak = [HIT_FLOOR] * len(KINDS)
        self.since = [HIT_GAP_S] * len(KINDS)
        self.alone = 0.0

    def _star(self, at: int, kind: int, gain: float) -> None:
        color, wide, _ = KINDS[kind]
        for k in range(-wide, wide + 1):
            if 0 <= at + k < self.n:
                g = gain * 0.45 ** abs(k)
                for c in range(3):
                    self.glow[at + k, c] = color[c] * g

    def _light(self, kind: int, gain: float) -> None:
        pitch = KINDS[kind][2]
        for base in range(0, self.n, pitch):
            at = base + self.luck.randrange(pitch)          # off the end of a short bar: no star there this time
            if at < self.n:
                self._star(at, kind, gain)

    def tick(self, dt: float) -> None:
        np.multiply(self.glow, math.exp(-dt / FADE_S), out=self.glow)
        flux = getattr(self.listener, "band_flux", None)
        bands = len(flux) if flux is not None else 0
        self.alone += dt
        for kind in range(len(KINDS)):
            lo, hi = bands * kind // 3, bands * (kind + 1) // 3
            value = max((float(flux[b]) for b in range(lo, hi)), default=0.0)
            self.peak[kind] = max(HIT_FLOOR, value, self.peak[kind] * math.exp(-PEAK_DECAY_HZ * dt))
            self.since[kind] += dt
            if value > HIT_FLOOR and value >= HIT_SHARE * self.peak[kind] and self.since[kind] >= HIT_GAP_S:
                self.since[kind] = self.alone = 0.0
                self._light(kind, 0.6 + 0.4 * value / self.peak[kind])
        if self.alone > ALONE_S:
            self.alone -= 0.25
            self._star(self.luck.randrange(self.n), self.luck.randrange(len(KINDS)), 0.8)

    def paint(self) -> None:
        np.copyto(self.out, self.glow)
