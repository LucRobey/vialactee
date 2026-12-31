"""
research/choreography/candidates/Slingshot_mode.py - the light is pulled back while the kick is away, and the kick lets it go.
Lead: transient
Secondary: none

From the last kick on, the light is pulled into a tight knot that gets smaller, brighter and more nervous. The kick
lets it go: a shot runs up the strip, further after a longer wait. A steady kick gives short shots; the kick that ends
a break crosses the whole strip.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    kick       fallback: every other trusted beat
    breakdown  fallback: no kick for 4 s
    band_sub, drums_level   live only: say sooner than breakdown that the kick has left or returned (kit.Floor)
    loudness   fallback: the energy

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
import math

from research.choreography.kit import WHITE, Hold, KitMode, Ration, follow

FULL_WAIT_S: float = 2.5


class Slingshot_mode(KitMode):
    """Slingshot. Lead: transient. Secondary: none."""

    LEAD: str = "transient"
    SECONDARY: tuple = ()

    def setup(self) -> None:
        self._wait = 0.0
        self._reach = 0.35
        self._since = 10.0
        self._power = 0.0
        self._hot = 0.0
        self._break = Hold(0.2, 0.0)
        self._shot = Ration(0.34)

    def draw(self, dt: float) -> None:
        ears = self.ears
        self._shot.tick(dt)
        self._wait += dt
        self._since += dt
        away = self._break(ears.breakdown, dt)
        if (ears.kick > 0.0 or ears.landed) and self._shot.take():
            self._reach = 0.35 + 0.65 * (1.0 - math.exp(-max(0.0, self._wait - 0.4) / FULL_WAIT_S))
            self._power = 0.6 + 0.4 * (1.0 if ears.landed else ears.kick)
            self._wait = self._since = 0.0
        self._hot = follow(self._hot, 1.0 if away else 0.0, 1.5, 0.15, dt)

        pulled = 1.0 - math.exp(-self._wait / 1.2)                          # 0 just let go, 1 fully drawn
        shake = 0.012 * self._hot * ears.level("loudness") * math.sin(37.0 * self.t)
        knot = 0.15 - 0.09 * pulled
        if self.upright:
            along, home = self.u, 0.03
        else:
            along, home = self.uc, 0.0
        warm = self.mood_colors[0]
        self.spot(along, home + shake, knot, warm, 0.45 + 0.55 * pulled)
        self.spot(along, home + shake, 0.5 * knot, WHITE, 0.25 * pulled + 0.6 * self._hot)
        run = min(1.0, self._since / (0.12 + 0.22 * self._reach))           # a longer shot flies a little longer
        head = self._reach * (1.0 - (1.0 - run) ** 2)
        fade = self._power * math.exp(-self._since / (0.12 + 0.35 * self._reach))
        self.bar(along, max(0.0, head - 0.55 * self._reach - 0.05), head, self.mood_colors[1], fade, 0.12)
        self.spot(along, head, 0.03, self.highlight_color, 1.2 * fade)
