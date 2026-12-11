"""The Grinch: the room is full of fairy lights; a green thief runs through it and steals every bulb. Darkness, two
eyes blink... then his heart grows three sizes and all the lights come back.

Lead: level (speed). A Christmas mode (theme "christmas" in config/modes.json).
"""
from modes.Christmas_mode_base import RED, ChristmasMode, ease, math, np

SEGMENTS = {"v1": 173, "v2": 173, "v3": 173, "v4": 173, "h00": 205, "h20": 91, "h30": 47, "h10": 86, "h11": 87, "h31": 48, "h32": 48}
# The thief's way through the room: (segment, +1 from its first LED or -1 from its last).
WAY = (("h00", 1), ("v1", -1), ("h10", 1), ("v2", 1), ("h11", -1), ("h20", 1), ("v3", -1), ("h31", 1), ("v4", 1), ("h32", -1), ("h30", 1))
TOTAL = 1304
ENJOY_S, STEAL_S, EYES_S, HEART_S, BACK_S = 3.0, 13.0, 3.0, 4.5, 3.0
LIME, EYE = (70.0, 255.0, 0.0), (255.0, 230.0, 0.0)
BODY, SACK = 12.0, 50.0
CORE_X, CORE_Y = 337.0, 120.0


class Grinch_mode(ChristmasMode):
    """The Grinch. Lead: level (speed)."""

    def bound(self) -> None:
        at = 0
        self.s = self.i.copy()
        for seg, way in WAY:
            if seg == self.seg:
                self.s = at + (self.i if way > 0 else SEGMENTS[seg] - 1 - self.i)
            at += SEGMENTS[seg]
        self.far = np.hypot(self.x - CORE_X, self.y - CORE_Y)
        self.loot = np.array(((255, 0, 0), (255, 170, 0), (0, 220, 20), (0, 90, 255)), dtype=np.float64)[(self.s.astype(int) // 3) % 4]

    def paint(self) -> None:
        now = self.t % (ENJOY_S + STEAL_S + EYES_S + HEART_S + BACK_S)
        if now < ENJOY_S:
            self.fairy()
            return
        now -= ENJOY_S
        if now < STEAL_S:
            thief = (TOTAL + SACK + 30.0) * now / STEAL_S
            self.fairy()
            np.subtract(self.s, thief, out=self.g)                 # dark behind him
            np.clip(self.g, 0.0, 1.0, out=self.g)
            np.multiply(self.out, self.g2, out=self.out)
            swag = SACK * now / STEAL_S                            # the sack grows
            np.subtract(self.s, thief - BODY - 2.0 - 0.5 * swag, out=self.g)
            np.abs(self.g, out=self.g)
            np.subtract(0.5 * swag, self.g, out=self.g)
            np.clip(self.g, 0.0, 1.0, out=self.g)
            np.multiply(self.loot, self.g2, out=self._tmp)
            np.maximum(self.out, self._tmp, out=self.out)
            self.band(self.s, thief - BODY, thief, LIME)
            return
        now -= STEAL_S
        if now < EYES_S:                                           # two yellow eyes at the top middle
            blink = 0.0 if 1.4 < now < 1.6 else ease(now * 2.0) * ease((EYES_S - now) * 3.0)
            if self.seg == "h20":
                self.blob(self.x, 325.0, 5.0, EYE, blink)
                self.blob(self.x, 350.0, 5.0, EYE, blink)
            return
        now -= EYES_S
        if now < HEART_S:                                          # bum-bum, bigger each time
            beat = now % 1.5
            size = 50.0 + 70.0 * (now // 1.5)
            pump = math.exp(-3.0 * beat) + (0.6 * math.exp(-4.0 * (beat - 0.4)) if beat > 0.4 else 0.0)
            np.subtract(size * (0.75 + 0.35 * min(1.0, pump)), self.far, out=self.g)
            np.multiply(self.g, 0.1, out=self.g)
            self.over(RED, 0.45 + 0.55 * min(1.0, pump))
            return
        now -= HEART_S
        self.fairy()                                               # the lights return, from the heart outwards
        np.subtract(400.0 * ease(now / BACK_S), self.far, out=self.g)
        np.multiply(self.g, 0.05, out=self.g)
        np.clip(self.g, 0.0, 1.0, out=self.g)
        np.multiply(self.out, self.g2, out=self.out)
