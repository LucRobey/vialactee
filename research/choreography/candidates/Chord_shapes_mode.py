"""
research/choreography/candidates/Chord_shapes_mode.py - every chord has its own shape and colour.
Lead: beat
Secondary: transient

Twelve poses of the eleven strips, all with about the same amount of light. The root of the chord picks the pose,
so a note always has its shape; a major chord is warm, a minor chord cool. The picture changes on a beat, once the
chord has lasted 0.2 s and the last pose has stood for a second. The old shape slides out while the new one fills.
The kick makes the lit shape swell a little.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    chord          fallback: the next pose every 8 beats; "N" (no chord) keeps the pose
    beat, no_beat  fallback: the beat of the listener
    kick           fallback: every other trusted beat

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
import math
from typing import Any

from research.choreography.kit import is_live, KitMode, Ration, chord_parts, follow, hue_colour

# indexed by the root, C first; neighbours in harmony (a fifth apart) look clearly different
POSES = (
    ("v2", "v3", "h20"),                        # C   the central arch
    ("h00", "h11", "h10", "h32"),               # C#  the left ladder
    ("v1", "v4", "h31", "h10"),                 # D   the outer gate
    ("h00", "h20", "h30", "h31"),               # D#  the ceiling
    ("v3", "v4", "h30", "h32"),                 # E   the right gate
    ("v1", "v2", "h11"),                        # F   the left gate
    ("v1", "v3", "h31"),                        # F#  one pillar in two, from the left
    ("v2", "v4", "h11"),                        # G   one pillar in two, from the right
    ("v1", "h00", "h30"),                       # G#  a long hook on the left
    ("v2", "h10", "h11", "h31", "h32"),         # A   the tree
    ("v4", "h20", "h30", "h32", "h31"),         # A#  the flag on the right
    ("v3", "h00", "h32"),                       # B   the T
)
STAND_S: float = 1.0
SURE_S: float = 0.2
SLIDE_S: float = 0.1            # time constant: a slide is over in about 0.25 s


class Chord_shapes_mode(KitMode):
    """Chord Shapes: the harmony poses the room. Lead: beat. Secondary: transient."""

    IS_GLOBAL: bool = True
    LEAD: str = "beat"
    SECONDARY: tuple = ("transient",)

    def setup(self) -> None:
        self._mine = [self.seg in pose or self.role == "composite" for pose in POSES]
        self._warm = [hue_colour(0.91 + 0.26 * ((i * 5) % 12) / 11.0) for i in range(12)]    # pink, red, orange, gold
        self._cool = [hue_colour(0.44 + 0.34 * ((i * 5) % 12) / 11.0) for i in range(12)]    # green, cyan, blue, violet
        self._pose, self._minor = 0, False
        self._heard: Any = None
        self._live = is_live(self.listener)
        self._slide = 0.22 if self._live else SLIDE_S       # a change that is not on the beat glides
        self._heard_for = 0.0
        self._stood = 10.0
        self._beats = 0
        self._open = 1.0 if self._mine[0] else 0.0
        self._swell = 0.0
        self._kick = Ration()
        self._ink = self._warm[0].copy()

    def _wanted(self, dt: float):
        ears = self.ears
        name = ears.chord()
        if name is None:
            self._beats += int(ears.beat)
            if self._beats >= 8:
                self._beats = 0
                return (self._pose + 7) % 12, not self._minor
            return self._pose, self._minor
        parts = chord_parts(name)
        if parts != self._heard:
            self._heard, self._heard_for = parts, 0.0
        self._heard_for += dt
        if parts is None or self._heard_for < (0.1 if self._live else SURE_S):
            return self._pose, self._minor
        return parts

    def draw(self, dt: float) -> None:
        ears = self.ears
        pose, minor = self._wanted(dt)
        self._stood += dt
        if (pose, minor) != (self._pose, self._minor) and self._stood >= STAND_S:
            if self._live or ears.beat or ears.no_beat or self._heard_for > 0.8:   # live: the chord is late already
                self._pose, self._minor, self._stood = pose, minor, 0.0
        self._kick.tick(dt)
        self._swell *= math.exp(-dt / 0.16)
        if ears.kick > 0.0 and self._kick.take():
            self._swell = 0.5 + 0.5 * ears.kick
        self._open = follow(self._open, 1.0 if self._mine[self._pose] else 0.0, self._slide, self._slide, dt)
        target = (self._cool if self._minor else self._warm)[self._pose]
        for c in range(3):
            self._ink[c] = follow(self._ink[c], target[c], self._slide, self._slide, dt)
        if self._open > 0.02:
            self.bar(self.uc, -0.1, 1.05 * self._open, self._ink, 0.62 + 0.38 * self._swell, 0.06)
