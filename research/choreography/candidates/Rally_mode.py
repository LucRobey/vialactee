"""
research/choreography/candidates/Rally_mode.py - the kick throws the ball up, the snare smashes it back.
Lead: transient
Secondary: none

One bright ball with a short tail. A kick sends it to the top in about 0.2 s, in the kick's colour; a snare sends it
back in the snare's colour. A second kick while it is already up makes it glow and hop in place. A harder hit makes a
bigger ball. Without drums the ball floats around the middle with the loudness.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    kick, snare   fallback: even and odd trusted beats
    loudness      fallback: the energy

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
import math

from research.choreography.kit import KitMode, Ration, clamp, follow

FLIGHT_S: float = 0.2
LOW, HIGH = 0.05, 0.95


class Rally_mode(KitMode):
    """Rally: a ball between the kick and the snare. Lead: transient. Secondary: none."""

    LEAD: str = "transient"
    SECONDARY: tuple = ()

    def setup(self) -> None:
        self._from = self._to = self._at = self._tail = 0.5
        self._flight = 1.0              # 0 leaving, 1 arrived
        self._size = 0.5
        self._glow = 0.0
        self._since_hit = 10.0
        self._throw = Ration(0.36)

    def draw(self, dt: float) -> None:
        ears = self.ears
        self._since_hit += dt
        self._throw.tick(dt)
        self._glow *= math.exp(-dt / 0.15)
        hit = ears.snare if ears.snare > 0.0 else ears.kick
        if hit > 0.0 and self._throw.take():
            goal = LOW if ears.snare > 0.0 else HIGH            # both at once: the snare wins
            if goal != self._to:
                self._from, self._to, self._flight = self._at, goal, 0.0
            self._glow, self._size, self._since_hit = 1.0, 0.4 + 0.6 * hit, 0.0
        if self._since_hit > 3.0:
            rest = 0.35 + 0.35 * ears.level("loudness") + 0.06 * math.sin(1.1 * self.t)
            self._at = follow(self._at, rest, 1.2, 1.2, dt)
            self._to, self._flight = 0.5, 1.0
        elif self._flight < 1.0:
            self._flight = min(1.0, self._flight + dt / FLIGHT_S)
            left = 1.0 - self._flight
            self._at = self._to + (self._from - self._to) * left * left
        self._tail = follow(self._tail, self._at, 0.09, 0.09, dt)

        hop = 0.05 * math.sin(math.pi * clamp(self._since_hit / 0.25)) * (1.0 if self._to == LOW else -1.0)
        at = self._at + (hop if self._flight >= 1.0 and self._since_hit < 0.25 else 0.0)
        colour = self.mood_colors[1] if self._to == LOW else self.mood_colors[0]
        width = max(0.022, 3.0 * self.led) * (0.8 + self._size)
        if abs(at - self._tail) > 0.02:
            self.bar(self.u, min(at, self._tail), max(at, self._tail), colour, 0.35, 0.08)
        self.spot(self.u, at, width * (1.0 + 0.6 * self._glow), colour, 0.8 + 0.4 * self._glow)
        self.spot(self.u, at, 0.45 * width, self.highlight_color, 0.4 + 0.6 * self._glow)
