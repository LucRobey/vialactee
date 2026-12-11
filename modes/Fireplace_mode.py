"""Fireplace: flames lick up the pillars, embers float off them, logs glow on the low rungs and a garland hangs above.

Lead: level (the fire burns higher when the music is loud). A Christmas mode (theme "christmas" in config/modes.json).
"""
from modes.Christmas_mode_base import ChristmasMode, math, np

EMBERS = 3


def _fire() -> np.ndarray:
    """Black, deep red, orange, yellow."""
    stops, colors = (0.0, 0.25, 0.6, 1.0), ((0, 0, 0), (170, 0, 0), (255, 80, 0), (255, 190, 30))
    t = np.linspace(0.0, 1.0, 256)
    return np.stack([np.interp(t, stops, [c[k] for c in colors]) for k in range(3)], axis=1)


class Fireplace_mode(ChristmasMode):
    """Fireplace. Lead: level (height of the flames)."""

    def bound(self) -> None:
        self.fire = _fire()
        self.u = self.i / self.n
        self.row = np.zeros(self.n, dtype=np.intp)
        self.wave = np.zeros(self.n)
        self.off = self.segment_phase_offset * 40.0
        self.glow = 0.5

    def _ripple(self, waves: float, speed: float, gain: float) -> None:
        np.multiply(self.u, waves * 6.283, out=self.wave)
        np.add(self.wave, self.off - self.t * speed, out=self.wave)
        np.sin(self.wave, out=self.wave)
        np.multiply(self.wave, gain, out=self.wave)
        np.add(self.g, self.wave, out=self.g)

    def _burn(self) -> None:
        np.clip(self.g, 0.0, 1.0, out=self.g)
        np.multiply(self.g, 255.0, out=self.g)
        self.row[:] = self.g
        np.take(self.fire, self.row, axis=0, out=self.out, mode="clip")

    def tick(self, dt: float) -> None:
        ctx = getattr(self.listener, "context", None)
        energy = float(getattr(ctx, "energy", 0.5)) if ctx is not None else 0.5
        self.glow += (1.0 - math.exp(-2.0 * dt)) * (energy - self.glow)

    def paint(self) -> None:
        if self.pillar:
            t = self.t
            lick = 0.10 * math.sin(2.3 * t + self.off) + 0.07 * math.sin(5.1 * t + 2.0 * self.off) + 0.04 * math.sin(9.7 * t + self.off)
            high = 0.42 + 0.30 * self.glow + lick
            np.multiply(self.u, -1.0 / high, out=self.g)
            np.add(self.g, 1.05, out=self.g)                      # hot at the foot, cold at the tip
            self._ripple(5.0, 11.0, 0.10)
            self._ripple(9.0, 17.0, 0.08)
            self._ripple(16.0, 27.0, 0.05)
            self._burn()
            for k in range(EMBERS):
                life = (t * (0.28 + 0.07 * k) + self.off + 0.37 * k) % 1.0
                at = (high + (1.0 - high) * life) * self.n
                self.blob(self.i, at, 1.0, (255.0, 90.0, 0.0), 1.0 - life)
        elif self.spatial.tier == "low":                          # the logs
            self.g.fill(0.36)
            self._ripple(3.0, 1.1, 0.12)
            self._ripple(7.0, -0.7, 0.08)
            self._burn()
        else:
            self.fairy(0.9, 1.6)
