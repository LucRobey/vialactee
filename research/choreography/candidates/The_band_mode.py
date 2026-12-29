"""
research/choreography/candidates/The_band_mode.py - each part of the chandelier is a musician.
Lead: level
Secondary: transient

Inner pillars: the bass, a slow column from the floor. Outer pillars: the drums, thrown down from the top.
Four bridges: guitars and keyboards, opening from their centre. Canopy: the singer, spreading from the centre of
each bar. One fixed colour per musician; a part goes dark when its musician stops. After 30 s without a voice the
canopy copies the instruments, dim.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    bass_level, other_level, drums_level    fallback: the low, middle and high third of the spectrum
    vocal_level, vocal_present              fallback: no voice
    drums_present, other_present            fallback: present

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
from research.choreography.kit import BASS, DRUMS, OTHER, VOICE, AutoRange, Hold, KitMode, Ration, clamp, follow

NO_VOICE_S: float = 30.0


class The_band_mode(KitMode):
    """The Band: one place and one colour per musician. Lead: level. Secondary: transient."""

    IS_GLOBAL: bool = True
    LEAD: str = "level"
    SECONDARY: tuple = ("transient",)

    def setup(self) -> None:
        self._bass = self._drums = self._other = self._voice = 0.0
        self._bass_range, self._other_range = AutoRange(), AutoRange()
        self._drums_in, self._other_in = Hold(0.3, 1.5, True), Hold(0.3, 1.5, True)
        self._voice_in = Hold(0.25, 1.5)
        self._throw = Ration()
        self._light = [1.0, 1.0, 1.0]           # bass, drums, instruments: 0 when the musician is away
        self._copy = 0.0

    def draw(self, dt: float) -> None:
        ears = self.ears
        raw_bass, raw_other = ears.level("bass_level", "low"), ears.level("other_level", "mid")
        self._bass = follow(self._bass, self._bass_range(raw_bass, dt), 0.15, 0.5, dt)
        self._other = follow(self._other, self._other_range(raw_other, dt), 0.5, 0.9, dt)
        singing = self._voice_in(ears.flag("vocal_present", False), dt)
        voice = clamp((ears.level("vocal_level") - 0.3) / 0.55) if singing and ears.slot("vocal_level") is not None else 0.0
        self._voice = follow(self._voice, voice, 0.05, 0.3, dt)

        self._throw.tick(dt)
        hit = ears.level("drums_level", "high") ** 1.5
        if hit > self._drums + 0.12 and self._throw.since > 0.06 and not self._throw.take():
            hit = self._drums                   # too soon after the last throw: let the bars keep falling back
        self._drums = follow(self._drums, hit, 0.02, 0.16, dt)

        here = (raw_bass > 0.12, self._drums_in(ears.flag("drums_present", True), dt), self._other_in(ears.flag("other_present", True), dt))
        for i in range(3):
            self._light[i] = follow(self._light[i], 1.0 if here[i] else 0.0, 0.1, 0.5, dt)
        alone = not singing and self._voice_in.age > NO_VOICE_S
        self._copy = follow(self._copy, 1.0 if alone else 0.0, 1.5, 0.5, dt)

        if self.role == "pillar" and not self.spatial.is_inner_pillar:
            self.bar(self.u, 1.0 - self._drums, 1.01, DRUMS, self._light[1] * (0.35 + 0.65 * self._drums))
        elif self.upright:
            self.bar(self.u, -0.1, 0.06 + 0.92 * self._bass, BASS, self._light[0] * (0.45 + 0.55 * self._bass), 0.05)
        elif self.role == "bridge":
            self.bar(self.uc, -0.1, 0.08 + 0.92 * self._other, OTHER, self._light[2] * (0.3 + 0.6 * self._other), 0.08)
        else:
            self.bar(self.uc, -0.1, 0.05 + 0.95 * self._voice, VOICE, clamp(3.0 * self._voice) * (0.4 + 0.6 * self._voice), 0.12)
            self.bar(self.uc, -0.1, 0.08 + 0.92 * self._other, OTHER, 0.3 * self._copy * self._light[2], 0.08)
