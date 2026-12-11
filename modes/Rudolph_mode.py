"""Rudolph: in the dark, one red nose wanders around the room. It stops, sniffs, then runs away.

Lead: level (speed). A Christmas mode.

The nose is a point of the room walking from corner to corner; each LED is lit by its distance to it. All segments
draw the same random numbers, so they agree on where it is.
"""
from modes.Christmas_mode_base import RED, ChristmasMode, math, np

# corners in room units (y = 0 at the top), and where one can go from each; the hops E-H, I-P, K-L cross a gap
SPOTS = {"A": (0, 16), "B": (205, 16), "C": (205, 73), "D": (205, 188), "E": (292, 73), "F": (292, 189), "G": (292, 245),
         "H": (292, 16), "I": (383, 16), "J": (383, 1), "K": (430, 1), "L": (431, 32), "M": (431, 85), "N": (431, 171),
         "O": (431, 204), "P": (383, 73), "Q": (383, 85), "R": (383, 171), "S": (383, 245)}
WAYS = ("AB", "BC", "CD", "CE", "EF", "FD", "FG", "HI", "IJ", "JK", "KL", "LM", "MN", "NO", "PQ", "QR", "RS", "QM", "RN",
        "EH", "IP")
NEXT = {s: tuple(w.replace(s, "") for w in WAYS if s in w) for s in SPOTS}
WALK, RUN = 60.0, 260.0                # room units a second
SNIFF_S, TRAIL_S = 1.8, 0.25
NOSE, HALO = 4.0, 26.0                 # room units


class Rudolph_mode(ChristmasMode):
    """Rudolph. Lead: level (speed)."""

    def bound(self) -> None:
        self.trail = np.zeros(self.n)
        self.dx, self.dy = np.zeros(self.n), np.zeros(self.n)

    def reset(self) -> None:
        self.trail.fill(0.0)
        self.a, self.b, self.gone = "A", "B", 0.0          # walking from a to b, `gone` room units so far
        self.sniff = 0.0                                   # seconds of sniffing left
        self.running = 0                                   # corners left to run
        self.walked = 0                                    # corners since the last sniff
        self._place()

    def _place(self) -> None:
        (ax, ay), (bx, by) = SPOTS[self.a], SPOTS[self.b]
        self.length = math.hypot(bx - ax, by - ay)
        u = min(1.0, self.gone / self.length)
        self.px, self.py = ax + u * (bx - ax), ay + u * (by - ay)

    def tick(self, dt: float) -> None:
        np.multiply(self.trail, math.exp(-dt / TRAIL_S), out=self.trail)
        if self.sniff > 0.0:
            self.sniff -= dt
            if self.sniff <= 0.0:
                self.running = self.dice.randrange(2, 5)
        else:
            gap = self.a + self.b in ("EH", "HE", "IP", "PI", "KL", "LK", "IJ", "JI")
            self.gone += dt * (RUN if self.running or gap else WALK)
            if self.gone >= self.length:
                self.gone -= self.length
                ways = [s for s in NEXT[self.b] if s != self.a] or [self.a]
                self.a, self.b = self.b, self.dice.choice(ways)
                self.running = max(0, self.running - 1)
                self.walked += 1
                if not self.running and self.walked >= 2 and self.dice.random() < 0.5:
                    self.sniff, self.gone, self.walked = SNIFF_S, 0.0, 0
        self._place()

    def paint(self) -> None:
        np.subtract(self.x, self.px, out=self.dx)
        np.subtract(self.y, self.py, out=self.dy)
        np.hypot(self.dx, self.dy, out=self.dx)
        wide = NOSE + (3.5 * math.sin(self.sniff / SNIFF_S * math.pi * 3.0) ** 2 if self.sniff > 0.0 else 0.0)
        np.subtract(wide + 1.0, self.dx, out=self.g)                  # the nose, and the trail it leaves
        np.clip(self.g, 0.0, 1.0, out=self.g)
        np.maximum(self.trail, self.g, out=self.trail)
        np.divide(self.dx, -HALO, out=self.g)                         # its glow on what is near
        np.add(self.g, 1.0, out=self.g)
        np.clip(self.g, 0.0, 1.0, out=self.g)
        np.multiply(self.g, self.g, out=self.g)
        np.multiply(self.g, 0.35 * wide / NOSE, out=self.g)
        np.maximum(self.g, self.trail, out=self.g)
        self.over(RED)
