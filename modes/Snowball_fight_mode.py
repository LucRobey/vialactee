"""Snowball Fight: two red pillars against two green ones. Snowballs fly along the rungs and splat; each hit costs the
team a piece of its pillars. The winners get the whole room, then the fight starts again.

Lead: level (speed). A Christmas mode (theme "christmas" in config/modes.json).
"""
from modes.Christmas_mode_base import GREEN, RED, WHITE, ChristmasMode, ease, math, np

# rung -> (left pillar, right pillar, height in room units, x of its two ends)
RUNGS = {"h11": ("v1", "v2", 73, 205, 292), "h10": ("v1", "v2", 189, 205, 292),
         "h32": ("v3", "v4", 85, 383, 431), "h31": ("v3", "v4", 171, 383, 431)}
NAMES = tuple(RUNGS)
TEAM = {"v1": 0, "v2": 1, "v3": 0, "v4": 1}
COLORS = (RED, GREEN)
HITS, EVERY_S, FLY_S, SPLAT_S, PARTY_S = 10, 0.9, 0.55, 1.0, 5.0
BALLS = 4                                             # balls and splats remembered


class Snowball_fight_mode(ChristmasMode):
    """Snowball Fight. Lead: level (speed)."""

    def reset(self) -> None:
        self.lives = [HITS, HITS]
        self.shown = [1.0, 1.0]                        # team columns as displayed, 0..1
        self.ball = [(0, 0, 99.0)] * BALLS             # (rung, thrower's team, age)
        self.next_ball = 1.0
        self.winner = -1
        self.party = 0.0

    def tick(self, dt: float) -> None:
        for team in (0, 1):
            self.shown[team] += (1.0 - math.exp(-8.0 * dt)) * (self.lives[team] / HITS - self.shown[team])
        for k in range(BALLS):
            rung, team, age = self.ball[k]
            self.ball[k] = (rung, team, age + dt)
            if age < FLY_S <= age + dt and self.winner < 0:
                self.lives[1 - team] -= 1
                if self.lives[1 - team] <= 0:
                    self.winner, self.party = team, 0.0
        if self.winner >= 0:
            self.party += dt
            if self.party > PARTY_S + 0.8:
                self.reset()
            return
        self.next_ball -= dt
        if self.next_ball <= 0.0:
            self.next_ball = EVERY_S * self.dice.uniform(0.6, 1.3)
            oldest = max(range(BALLS), key=lambda k: self.ball[k][2])
            self.ball[oldest] = (self.dice.randrange(len(NAMES)), self.dice.randrange(2), 0.0)

    def paint(self) -> None:
        if self.winner >= 0 and self.party > 0.8:                       # the winners run through the room
            self.twinkle(5.0, 0.5)
            self.over(COLORS[self.winner], ease((self.party - 0.8) * 2.0) * ease((PARTY_S + 0.8 - self.party) * 2.0))
            self.stars(WHITE, share=0.15, rate=5.0)
            return
        if self.pillar:
            team = TEAM.get(self.seg, 0)
            self.band(self.i, -1.0, self.shown[team] * self.n, COLORS[team])
        elif self.seg not in RUNGS:                                     # the canopy keeps the score, red against green
            edge = 431.0 * self.shown[0] / max(0.05, self.shown[0] + self.shown[1])
            self.twinkle(3.0, 0.5)
            np.multiply(self.g, self.bulb_on, out=self.g)
            np.copyto(self._inv, self.g2)
            for team in (0, 1):
                np.less(self.x, edge, out=self.g) if team == 0 else np.greater_equal(self.x, edge, out=self.g)
                self._rgb[:] = COLORS[team]
                np.multiply(self.g2, self._rgb, out=self._tmp)
                np.multiply(self._tmp, self._inv, out=self._tmp)
                np.add(self.out, self._tmp, out=self.out)
        for rung, team, age in self.ball:
            left, right, y, x0, x1 = RUNGS[NAMES[rung]]
            if age < FLY_S and self.seg == NAMES[rung]:
                u = age / FLY_S
                at, back = (x0 + (x1 - x0) * u, -1.0) if team == 0 else (x1 - (x1 - x0) * u, 1.0)
                self.band(self.x, min(at, at + 16 * back), max(at, at + 16 * back), COLORS[team], 0.5)
                self.blob(self.x, at, 4.0, WHITE)
            elif FLY_S <= age < FLY_S + SPLAT_S and self.seg == (right if team == 0 else left):
                u = (age - FLY_S) / SPLAT_S
                self.blob(self.y, y, 6.0 + 16.0 * ease(u * 4.0), WHITE, 1.0 - ease(u))
