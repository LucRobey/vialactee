"""Northern Lights: slow green and violet curtains drift over the room, with a shooting star now and then.

Lead: level (speed). A Christmas mode (theme "christmas" in config/modes.json).
"""
from modes.Christmas_mode_base import WHITE, ChristmasMode, np

STAR_EVERY_S, STAR_S = 5.0, 1.4
# From the floor to the top, through cyan and blue: a straight blend of green and violet is grey in the middle.
SKY = ((0, 255, 50), (0, 255, 140), (0, 160, 255), (40, 40, 255), (150, 0, 255))


class Northern_lights_mode(ChristmasMode):
    """Northern Lights. Lead: level (speed)."""

    def bound(self) -> None:
        high = np.clip(1.0 - self.y / 245.0, 0.0, 1.0)
        self.hue = np.stack([np.interp(high, np.linspace(0.0, 1.0, len(SKY)), [c[k] for c in SKY]) for k in range(3)], axis=1)
        self.a1, self.a2, self.a3 = self.x * 0.018 + self.y * 0.010, self.x * 0.041 - self.y * 0.016, self.y * 0.045 + self.x * 0.008
        self.wave = np.zeros(self.n)
        self.path = self.x + 0.45 * self.y

    def _curtain(self, angle: np.ndarray, speed: float, gain: float) -> None:
        np.add(angle, self.t * speed, out=self.wave)
        np.sin(self.wave, out=self.wave)
        np.multiply(self.wave, gain, out=self.wave)
        np.add(self.g, self.wave, out=self.g)

    def paint(self) -> None:
        self.g.fill(0.42)
        self._curtain(self.a1, 0.9, 0.30)
        self._curtain(self.a2, -0.7, 0.22)
        self._curtain(self.a3, 1.6, 0.16)
        np.clip(self.g, 0.0, 1.0, out=self.g)
        np.multiply(self.g, self.g, out=self.g)
        np.multiply(self.hue, self.g2, out=self.out)
        self.stars(WHITE, share=0.03, gain=0.8)
        age = self.t % STAR_EVERY_S
        if age < STAR_S and not self.pillar:                  # it crosses the bars from left to right
            head = -20.0 + 620.0 * age / STAR_S
            np.subtract(head, self.path, out=self.g)          # 0 at the head, larger along the tail
            np.divide(self.g, -60.0, out=self.wave)
            np.add(self.wave, 1.0, out=self.wave)
            np.greater_equal(self.g, 0.0, out=self.g)
            np.multiply(self.g, self.wave, out=self.g)
            self.over(WHITE)
