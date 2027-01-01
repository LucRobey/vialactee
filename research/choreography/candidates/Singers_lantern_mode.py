"""
research/choreography/candidates/Singers_lantern_mode.py - the louder someone sings, the wider the light opens.
Lead: level
Secondary: none

An ember at the centre of the strip. The voice opens it into a warm light with soft edges, up to 60% of the strip,
following the strength of the singer: phrases and held notes are seen, not only on and off. After 20 s without a
voice it follows the instruments, at half width and in their colour.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    vocal_level   fallback: the instruments
    other_level   fallback: the middle third of the spectrum

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
from research.choreography.kit import OTHER, VOICE, AutoRange, KitMode, clamp, follow

CLOSED, OPEN = 0.35, 0.85       # vocal_level: a fixed scale, so that noise never opens the lantern
NO_VOICE_S: float = 20.0


class Singers_lantern_mode(KitMode):
    """Singer's Lantern. Lead: level. Secondary: none."""

    LEAD: str = "level"
    SECONDARY: tuple = ()

    def setup(self) -> None:
        self._wide = 0.0
        self._other = 0.0
        self._without = 0.0
        self._stand_in = 0.0
        self._range = AutoRange()

    def draw(self, dt: float) -> None:
        level = self.ears.slot("vocal_level")
        voice = 0.0 if level is None else clamp((level - CLOSED) / (OPEN - CLOSED))
        self._wide = follow(self._wide, voice, 0.06, 0.35, dt)
        self._without = 0.0 if voice > 0.35 else self._without + dt
        away = level is None or self._without > NO_VOICE_S
        self._stand_in = follow(self._stand_in, 1.0 if away else 0.0, 1.5, 0.3, dt)
        self._other = follow(self._other, self._range(self.ears.level("other_level", "mid"), dt), 0.3, 0.6, dt)
        self.spot(self.uc, 0.0, 0.05, VOICE, 0.5)
        self.spot(self.uc, 0.0, 0.05 + 0.55 * self._wide, VOICE, 0.25 + 0.75 * self._wide)
        self.spot(self.uc, 0.0, 0.05 + 0.28 * self._other, OTHER, 0.5 * self._stand_in * (0.3 + 0.7 * self._other))
