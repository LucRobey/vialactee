"""
research/choreography/candidates/Spotlight_mode.py - when someone sings, everything steps back and one place lights up.
Lead: level
Secondary: transient

Voice: the central arch (the two inner pillars and the bar that joins them) glows in one warm colour and swells with
the singer; the rest is black but for a faint tick of the kick on the outer pillars. No voice: the arch goes black
and the eight other strips play the band. Each side stays at least 2 s; the change takes 0.4 s. After 20 s without a
voice the two sides swap every 8 bars.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    vocal_present, vocal_level   fallback: the middle of the spectrum against the bass
    other_level, kick, beat      fallback: the middle of the spectrum, every other trusted beat

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
import math

from research.choreography.kit import DRUMS, OTHER, VOICE, AutoRange, Hold, KitMode, Ration, clamp, follow

STAY_S: float = 2.0
NO_VOICE_S: float = 20.0
SWAP_BEATS: int = 32


class Spotlight_mode(KitMode):
    """Spotlight: the singer takes the room. Lead: level. Secondary: transient."""

    IS_GLOBAL: bool = True
    LEAD: str = "level"
    SECONDARY: tuple = ("transient",)

    def setup(self) -> None:
        self._in_arch = self.seg in ("v2", "v3", "h20") or self.role == "composite"
        self._voice_in = Hold(0.25, 1.5)
        self._sung = False
        self._stood = 10.0
        self._side = 0.0                # 0 the band, 1 the singer
        self._voice = self._other = self._punch = 0.0
        self._range = AutoRange()
        self._kick = Ration()
        self._beats = 0

    def draw(self, dt: float) -> None:
        ears = self.ears
        level = ears.slot("vocal_level")
        sings = ears.flag("vocal_present", ears.level("band_mid", "mid") > ears.level("band_bass", "low"))
        singing = self._voice_in(sings, dt)
        self._stood += dt
        want = singing
        if not singing and self._voice_in.age > NO_VOICE_S:
            self._beats += int(ears.beat)
            want = (self._beats // SWAP_BEATS) % 2 == 1
        else:
            self._beats = 0
        if want != self._sung and self._stood >= STAY_S:
            self._sung, self._stood = want, 0.0
        step = dt / 0.4
        self._side += clamp((1.0 if self._sung else 0.0) - self._side, -step, step)

        self._other = follow(self._other, self._range(ears.level("other_level", "mid"), dt), 0.3, 0.6, dt)
        heard = clamp((level - 0.3) / 0.55) if singing and level is not None else 0.7 * self._other
        self._voice = follow(self._voice, heard, 0.05, 0.3, dt)
        self._kick.tick(dt)
        self._punch *= math.exp(-dt / 0.16)
        if ears.kick > 0.0 and self._kick.take():
            self._punch = 0.5 + 0.5 * ears.kick

        if self._in_arch:
            self.bar(self.along, -0.1, 0.3 + 0.75 * self._voice, VOICE, self._side * (0.3 + 0.7 * self._voice), 0.12)
        elif self.role == "pillar":
            band = 1.0 - self._side
            self.bar(self.u, -0.1, 0.1 + 0.8 * self._punch, DRUMS, band * (0.3 + 0.7 * self._punch), 0.06)
            self.bar(self.u, -0.1, 0.05, DRUMS, self._side * 0.35 * self._punch)
        elif self.role == "bridge":
            self.bar(self.uc, -0.1, 0.15 + 0.9 * self._other, OTHER, (1.0 - self._side) * (0.35 + 0.5 * self._other), 0.1)
        else:
            self.bar(self.uc, 0.95 - 0.9 * self._other, 1.1, self.mood_colors[1], (1.0 - self._side) * 0.6, 0.1)
