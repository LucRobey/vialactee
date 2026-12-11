"""Christmas Tree Meter: each pillar is a green tree that rises with the music. A red bauble sits at the highest point
it reached, and a white star lights when it gets to the top.

Lead: level (height of the trees). Secondary: beat (the trees pump a little). A Christmas mode.

With d = 0.65 energy + 0.35 pulse, and low / top its slowly forgotten lowest and highest values:
    height = 0.10 + 0.35 d / top + 0.55 (d - low) / (top - low)
so a quiet song uses the whole pillar too.

Heard signals (listener.signals, through utils/heard.py): kick, kick_present, no_beat; none of them is
rated by the owner yet. While `kick` is empty the pump follows the tracked beat.
"""
from modes.Christmas_mode_base import GOLD, RED, WHITE, ChristmasMode, math, np
from utils.heard import Heard

NEEDLES = (0.0, 190.0, 15.0)
STAR, LIGHT_EVERY = 9, 17              # LEDs of the star; LEDs between two gold lights in the tree
STAR_AT, STAR_GAP_S, STAR_S = 0.9, 1.5, 0.7
RISE_HZ, FALL_HZ = 22.0, 5.0
HOLD_S, GRAVITY = 0.4, 1.1             # the bauble: how long it stays up; pillars a second, a second
FORGET_HZ = 0.03


class Christmas_tree_meter_mode(ChristmasMode):
    """Christmas Tree Meter. Lead: level (height). Secondary: beat (pump)."""

    SECONDARY: tuple = ("beat",)

    def bound(self) -> None:
        self.heard = Heard(self)
        self.lights = ((np.arange(self.n) % LIGHT_EVERY) >= LIGHT_EVERY - 3).astype(np.float64)
        self.tree = np.zeros(self.n)

    def reset(self) -> None:
        self.heard.reset()
        self.low, self.top = 1.0, 0.35
        self.height = self.bauble = 0.1
        self.hold = self.fall = self.star = 0.0
        self.since_star = STAR_GAP_S

    def tick(self, dt: float) -> None:
        self.heard.update()
        ctx = getattr(self.listener, "context", None)
        energy = float(getattr(ctx, "energy", 0.5)) if ctx is not None else 0.5
        d = max(0.0, min(1.0, 0.65 * energy + 0.35 * self.heard.pulse(self.beat_pulse())))
        forget = 1.0 - math.exp(-FORGET_HZ * dt)
        self.low = min(d, self.low + forget * (d - self.low))
        self.top = max(d, self.top + forget * (d - self.top), 0.2)
        goal = 0.10 + 0.35 * d / self.top + 0.55 * (d - self.low) / max(0.2, self.top - self.low)
        goal = min(1.0, goal)
        self.height += (1.0 - math.exp(-dt * (RISE_HZ if goal > self.height else FALL_HZ))) * (goal - self.height)
        if self.height >= self.bauble:
            self.bauble, self.hold, self.fall = self.height, HOLD_S, 0.0
        else:
            self.hold -= dt
            if self.hold < 0.0:
                self.fall += GRAVITY * dt
                self.bauble = max(self.height, self.bauble - self.fall * dt)
        self.since_star += dt
        self.star *= math.exp(-dt / STAR_S)
        if self.height > STAR_AT and self.since_star >= STAR_GAP_S:
            self.star, self.since_star = 1.0, 0.0

    def paint(self) -> None:
        if not self.pillar:
            self.fairy(0.3)
            if self.star > 0.02:
                self.stars(WHITE, share=0.12, gain=self.star, rate=4.0)
            return
        tall = self.n - STAR
        np.subtract(self.height * tall, self.i, out=self.tree)
        np.clip(self.tree, 0.0, 1.0, out=self.tree)
        self.twinkle(1.5, 0.75)
        np.multiply(self.g, self.tree, out=self.g)
        self.over(NEEDLES)
        np.multiply(self.lights, self.tree, out=self.g)
        self.over(GOLD)
        at = self.bauble * tall
        self.blob(self.i, at, 5.0, (0.0, 0.0, 0.0))
        self.blob(self.i, at, 3.0, RED)
        if self.star > 0.02:
            self.band(self.i, tall, self.n, WHITE, self.star)
