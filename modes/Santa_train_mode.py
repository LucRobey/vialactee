"""Santa's Train: a little train with a headlight and coloured wagons rides around the room, past starry windows.

Lead: level (the train goes a little faster when the music is loud). A Christmas mode (theme "christmas" in config/modes.json).
"""
from modes.Christmas_mode_base import BLUE, GOLD, GREEN, MAGENTA, RED, WARM, WHITE, ChristmasMode, np

# The track, corner by corner in room units; None is a tunnel of 60 units.
TRACK = ((0, 16), (205, 16), (205, 73), (292, 73), (292, 245), None, (383, 245), (383, 171), (431, 171), (431, 85),
         (383, 85), (383, 73), None, (292, 16), (383, 16), None, (383, 1), (430, 1), None)
TUNNEL, SPEED, BEAM, WAGON, GAP, ENGINE = 60.0, 110.0, 26, 12, 4, 18
WAGONS = (GREEN, GOLD, BLUE, MAGENTA, GREEN, GOLD, RED)


def _train() -> np.ndarray:
    """Colour of the train, from the tip of its headlight beam (row 0) to its tail."""
    rows = [tuple(0.6 * c * (k / BEAM) ** 2 for c in (255, 220, 120)) for k in range(BEAM)]
    rows += [WHITE] * 4 + [RED] * (ENGINE - 8) + [GOLD] * 4
    for color in WAGONS:
        rows += [(0, 0, 0)] * GAP + [color] * WAGON
    rows += [(0, 0, 0)] * 2 + [RED] * 2
    return np.array([(0, 0, 0)] + rows + [(0, 0, 0)], dtype=np.float64)


class Santa_train_mode(ChristmasMode):
    """Santa's Train. Lead: level (speed)."""

    def bound(self) -> None:
        self.train = _train()
        self.s = np.full(self.n, -1e6)
        self.row = np.zeros(self.n, dtype=np.intp)
        at, here = 0.0, None
        for corner in TRACK:
            if corner is None:
                at, here = at + TUNNEL, None
                continue
            if here is not None:
                dx, dy = corner[0] - here[0], corner[1] - here[1]
                length = abs(dx) + abs(dy)
                along = ((self.x - here[0]) * dx + (self.y - here[1]) * dy) / length
                off = np.abs((self.x - here[0]) * dy - (self.y - here[1]) * dx) / length
                on = (off < 2.0) & (along >= -1.0) & (along <= length + 1.0) & (self.s < 0.0)
                self.s[on] = at + np.maximum(0.0, along[on])
                at += length
            here = corner
        self.length = at + len(self.train)

    def paint(self) -> None:
        self.stars(WARM, share=0.10, gain=0.7)
        head = (self.t * SPEED) % self.length                # the tip of the beam
        np.subtract(head, self.s, out=self.g)
        np.clip(self.g, 0, len(self.train) - 1, out=self.g)
        self.row[:] = self.g
        np.take(self.train, self.row, axis=0, out=self._tmp, mode="clip")
        np.maximum(self.out, self._tmp, out=self.out)
