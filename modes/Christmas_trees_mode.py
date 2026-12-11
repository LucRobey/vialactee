"""Christmas Trees: four trees grow from the floor, dress up bauble by bauble, get a star, and twinkle; then the baubles
drop and bounce, and the trees shrink back.

Lead: level (speed). A Christmas mode (theme "christmas" in config/modes.json).
"""
from modes.Christmas_mode_base import BLUE, GOLD, MAGENTA, RED, WHITE, ChristmasMode, bounce, ease, math, np

GROW_S, DRESS_S, SHINE_S, DROP_S, SHRINK_S = 4.0, 6.0, 8.0, 3.5, 2.5
BAUBLE_EVERY, BAUBLE, STAR = 18, 3.0, 8
NEEDLES = (0.0, 170.0, 15.0)
COLORS = (RED, GOLD, BLUE, MAGENTA)
LATE = {"v1": 0.0, "v2": 0.3, "v3": 0.6, "v4": 0.9}     # the trees grow one after the other
GRAVITY = 400.0


class Christmas_trees_mode(ChristmasMode):
    """Christmas Trees. Lead: level (speed)."""

    def bound(self) -> None:
        self.spots = list(range(12, self.n - STAR - 8, BAUBLE_EVERY))
        order = np.random.RandomState(int(self.segment_phase_offset * 1000)).permutation(len(self.spots))
        self.order = [int(k) for k in order]

    def paint(self) -> None:
        now = self.t % (GROW_S + DRESS_S + SHINE_S + DROP_S + SHRINK_S)
        end = now - GROW_S - DRESS_S - SHINE_S
        if not self.pillar:                               # the bars: a garland that grows out with the dressing
            reach = ease((now - GROW_S) / DRESS_S) * (1.0 - ease((end - DROP_S) / SHRINK_S))
            self.fairy()
            np.subtract(reach * (self.n / 2.0 + 2.0), self.mid, out=self.g)
            np.clip(self.g, 0.0, 1.0, out=self.g)
            np.multiply(self.out, self.g2, out=self.out)
            return
        tall = ease((now - LATE.get(self.seg, 0.0)) / (GROW_S - 0.9)) * (1.0 - ease((end - DROP_S) / SHRINK_S))
        self.twinkle(1.5, 0.75)
        np.multiply(self.g, 1.0, out=self.g)
        np.subtract(tall * (self.n - STAR), self.i, out=self._inv[:, 0])
        np.clip(self._inv, 0.0, 1.0, out=self._inv)
        np.multiply(self.g, self._inv[:, 0], out=self.g)
        self.over(NEEDLES)
        dressing = now - GROW_S
        for rank, k in enumerate(self.order):
            age = dressing - DRESS_S * rank / max(1, len(self.order))
            if age <= 0.0:
                continue
            at, size = float(self.spots[k]), BAUBLE * min(1.0, age * 5.0)
            fade = 1.0
            fall = end - 0.08 * rank                       # the drop, one bauble after another
            if fall > 0.0:
                fall_s = math.sqrt(2.0 * at / GRAVITY)
                at = at - 0.5 * GRAVITY * fall * fall if fall < fall_s else 3.0 + bounce(fall - fall_s, at, fall_s)
                fade = 1.0 - ease((fall - fall_s - 0.6) * 2.0)
            self.blob(self.i, at, size + 2.0, (0.0, 0.0, 0.0), fade)          # a dark rim, so it reads on green
            self.blob(self.i, at, size, WHITE if age < 0.12 else COLORS[k % len(COLORS)], fade)
        star = ease(dressing - DRESS_S) * (1.0 - ease(end - DROP_S + 0.5))
        self.band(self.i, self.n - STAR, self.n, GOLD, star * (0.75 + 0.25 * math.sin(self.t * 4.0)))
