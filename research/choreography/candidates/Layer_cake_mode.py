"""
research/choreography/candidates/Layer_cake_mode.py - when a musician plays louder, its slice gets thicker.
Lead: level
Secondary: none

Four slices stacked on the strip, with a thin black gap between them: bass at the bottom, then the instruments,
then the voice, and the drums as a small jumping crown. Slices have a real thickness (up to 29, 29, 29 and 12% of
the strip), so a quiet band leaves black above. On a horizontal strip the stack grows from the centre both ways.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    bass_level, other_level, drums_level   fallback: the low, middle and high third of the spectrum
    vocal_level                            fallback: no voice slice

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
from research.choreography.kit import BASS, DRUMS, OTHER, VOICE, AutoRange, KitMode, Ration, clamp, follow

GAP: float = 0.012


class Layer_cake_mode(KitMode):
    """Layer Cake: one slice per musician. Lead: level. Secondary: none."""

    LEAD: str = "level"
    SECONDARY: tuple = ()

    def setup(self) -> None:
        self._bass = self._other = self._voice = self._drums = 0.0
        self._ranges = [AutoRange(), AutoRange(), AutoRange()]
        self._jump = Ration(0.34)

    def draw(self, dt: float) -> None:
        ears = self.ears
        self._bass = follow(self._bass, self._ranges[0](ears.level("bass_level", "low"), dt), 0.08, 0.3, dt)
        self._other = follow(self._other, self._ranges[1](ears.level("other_level", "mid"), dt), 0.1, 0.4, dt)
        voice = ears.slot("vocal_level")
        self._voice = follow(self._voice, 0.0 if voice is None else clamp((voice - 0.3) / 0.55), 0.06, 0.35, dt)
        drums = self._ranges[2](ears.level("drums_level", "high"), dt)
        self._jump.tick(dt)
        if drums > self._drums + 0.2 and self._jump.since > 0.06 and not self._jump.take():
            drums = self._drums
        self._drums = follow(self._drums, drums, 0.03, 0.25, dt)

        foot = -0.02
        foot = self._slice(foot, 0.31 * self._bass, BASS, 0.9)
        foot = self._slice(foot, 0.29 * self._other, OTHER, 0.6)
        foot = self._slice(foot, 0.29 * self._voice, VOICE, 0.85)
        self._slice(foot, 0.12 * self._drums, DRUMS, 1.0)

    def _slice(self, foot: float, size: float, colour, gain: float) -> float:
        """Draw one slice from `foot` up and return where the next one starts."""
        if size < 0.01:
            return foot
        self.bar(self.along, foot, foot + size, colour, gain)
        return foot + size + GAP
