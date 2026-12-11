"""Snow Globe: flakes fall down the pillars, snow piles up and frosts the bars, then someone shakes the globe.

Lead: level (speed). A Christmas mode (theme "christmas" in config/modes.json).
"""
from modes.Christmas_mode_base import ICE, WHITE, ChristmasMode, ease, math, np

FALL_S, SHAKE_S = 20.0, 4.0
FLAKES, DEEP = 7, 0.45                    # flakes on a pillar, share of it under the snow at the end


class Snow_globe_mode(ChristmasMode):
    """Snow Globe. Lead: level (speed)."""

    def bound(self) -> None:
        mix = np.random.RandomState(int(self.segment_phase_offset * 1000) + 1)
        self.flakes = [(float(a), float(b)) for a, b in zip(mix.uniform(22, 50, FLAKES), mix.uniform(0, 1, FLAKES))]
        self.grain = np.concatenate([self.noise, self.noise])

    def paint(self) -> None:
        now = self.t % (FALL_S + SHAKE_S)
        shake = now - FALL_S
        fill = now / FALL_S if shake < 0.0 else 1.0 - ease(shake / 1.2)
        if self.pillar:
            snow = DEEP * self.n * fill
            self.band(self.i, -2.0, snow, ICE if snow < 1.0 else (190.0, 225.0, 255.0))
            if shake < 0.0:
                span = self.n + 20.0
                for speed, phase in self.flakes:
                    at = self.n + 5.0 - (phase * span + self.t * speed) % span
                    if at > snow:
                        self.blob(self.i, at, 1.5, WHITE)
        else:                                          # frost: more and more LEDs freeze
            np.subtract(0.75 * fill, self.noise, out=self.g)
            np.multiply(self.g, 6.0, out=self.g)
            self.over(ICE)
        if shake > 0.0:                                # everything swirls: a grain rushing up, back, and settling
            slide = 60.0 * shake + 40.0 * math.sin(shake * 5.0)
            k = int(slide) % self.n
            np.copyto(self.g, self.grain[k:k + self.n][::-1])
            np.subtract(self.g, 0.72, out=self.g)
            np.multiply(self.g, 5.0, out=self.g)
            self.over(WHITE, ease(shake * 2.0) * ease((SHAKE_S - shake) * 1.0))
