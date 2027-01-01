"""
research/choreography/candidates/The_bounce_mode.py - boum on the floor, tchak on the ceiling.
Lead: transient
Secondary: level

One block of light for the whole room. A kick slams it to the floor, a snare throws it to the ceiling, in a tenth
of a second. The same drum twice makes it squash and glow where it is. Loudness sets its thickness. Without drums it
floats at mid height and drifts with the instruments; the first kick slams it down.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    kick, snare       fallback: even and odd trusted beats
    drums_present     fallback: a kick or a snare in the last 3 s
    loudness, other_level   fallback: the energy, the middle of the spectrum

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
import math

from research.choreography.kit import Hold, KitMode, Ration, follow

FLOOR, CEILING = 0.10, 0.90
FLIGHT_S: float = 0.04          # time constant: arrived in about 0.1 s


class The_bounce_mode(KitMode):
    """The Bounce: kick against snare. Lead: transient. Secondary: level."""

    IS_GLOBAL: bool = True
    LEAD: str = "transient"
    SECONDARY: tuple = ("level",)

    def setup(self) -> None:
        self._at, self._goal = 0.5, 0.5
        self._glow = 0.0
        self._thick = 0.12
        self._drift = 0.0
        self._since_hit = 10.0
        self._drums = Hold(0.0, 1.0)
        self._jump = Ration()

    def draw(self, dt: float) -> None:
        ears = self.ears
        self._jump.tick(dt)
        self._since_hit += dt
        self._glow *= math.exp(-dt / 0.18)
        hit = ears.snare if ears.snare > 0.0 else ears.kick
        if hit > 0.0:
            self._since_hit = 0.0
            goal = CEILING if ears.snare > 0.0 else FLOOR
            if self._jump.take():
                self._goal = goal
                self._glow = max(self._glow, 0.4 + 0.6 * hit)
        playing = self._drums(self._since_hit < 0.1 or ears.flag("drums_present", self._since_hit < 3.0) and self._since_hit < 3.0, dt)
        self._drift = follow(self._drift, ears.level("other_level", "mid"), 1.0, 1.5, dt)
        if playing and self._goal != 0.5:
            self._at = follow(self._at, self._goal, FLIGHT_S, FLIGHT_S, dt)
        else:
            self._goal = 0.5
            self._at = follow(self._at, 0.5 + 0.22 * (self._drift - 0.5) + 0.08 * math.sin(0.9 * self.t), 0.7, 0.7, dt)
        self._thick = follow(self._thick, 0.07 + 0.13 * ears.level("loudness"), 0.2, 0.6, dt)
        thick = self._thick * (1.0 - 0.3 * self._glow)
        up = max(0.0, min(1.0, (self._at - 0.2) / 0.6))
        self.bar(self.alt, self._at - thick, self._at + thick, self.mood_colors[0], (1.0 - up) * (0.6 + 0.4 * self._glow), 0.04)
        self.bar(self.alt, self._at - thick, self._at + thick, self.mood_colors[1], up * (0.6 + 0.4 * self._glow), 0.04)
