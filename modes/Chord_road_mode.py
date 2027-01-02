"""
modes/Chord_road_mode.py - each chord has its colour, and the chords of the song go by like a road.
Lead: spectrum
Secondary: none

The last six chords as wide blocks of colour. A new chord pushes in from one end and the others move along, so a song
that turns on four chords shows the same colours coming back in the same order. The root gives the hue, a minor
chord is darker. The newest block is the brightest. "No chord" dims it.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    chord   fallback: a new block every 8 beats, or every 5 s without a beat, in the colours of the mood

Chosen by the owner on 2027-01-01 from the films of the choreography lab. No array is created in run().
"""
import numpy as np

from modes.Kit_mode_base import is_live, KitMode, chord_colours, chord_parts, follow

BLOCKS: int = 6
SURE_S: float = 0.35
PUSH_S: float = 0.5


class Chord_road_mode(KitMode):
    """Chord Road: the last six chords. Lead: spectrum. Secondary: none."""

    LEAD: str = "spectrum"
    SECONDARY: tuple = ()

    def setup(self) -> None:
        self._inks = chord_colours()
        self._road = np.zeros((BLOCKS + 1, 3))      # newest first; one more for the block that leaves
        self._push = 1.0                            # 0 a block starts to enter, 1 it is in
        self._now = self._heard = None
        self._heard_for = 0.0
        self._dim = 1.0
        self._sure = 0.15 if is_live(self.listener) else SURE_S     # live: the chord comes 0.4 s late already
        self._beats = 0
        self._alone = 5.0                           # seconds since a block came without a chord name

    def _enter(self, ink) -> None:
        for i in range(BLOCKS, 0, -1):
            self._road[i] = self._road[i - 1]
        self._road[0] = ink
        self._push = 0.0

    def draw(self, dt: float) -> None:
        name = self.ears.chord()
        parts = chord_parts(name)
        if name is None:
            self._beats += int(self.ears.beat)
            self._alone += dt
            if self._beats >= 8 or self._beats == 0 and self._alone >= 5.0:
                self._beats, self._alone = 0, 0.0
                self._now = ((self._now or 0) + 1) % 3
                self._enter(self.mood_colors[self._now])
        else:
            if parts != self._heard:
                self._heard, self._heard_for = parts, 0.0
            self._heard_for += dt
            if parts is not None and parts != self._now and self._heard_for >= self._sure:
                self._now = parts
                self._enter(self._inks[parts[0] + (12 if parts[1] else 0)])
        self._dim = follow(self._dim, 0.5 if name is not None and parts is None else 1.0, 0.3, 0.5, dt)
        self._push = min(1.0, self._push + dt / PUSH_S)
        slide = self._push * self._push * (3.0 - 2.0 * self._push) - 1.0        # -1 outside, 0 in place
        width = 1.0 / BLOCKS
        gap = min(max(0.06 * width, 0.8 * self.led), 0.25 * width)              # a very short strip keeps its light
        for i in range(BLOCKS + 1):                                             # seven blocks: not a loop over LEDs
            lo = (i + slide) * width
            gain = 0.95 * self._dim if i == 0 else 0.62 - 0.06 * i
            self.bar(self.u, lo + gap, lo + width - gap, self._road[i], gain)
