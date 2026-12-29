"""
research/choreography/candidates/Groove_loop_mode.py - the strip is one bar of the drums, and a light reads it round and round.
Lead: beat
Secondary: level

Eight cells: each beat of the bar and its half. A thin cursor walks along the strip once per bar and stamps each cell
with what was played there: kick colour, snare colour, or a faint dot for neither. A stamp stays until the cursor is
back, so the drum pattern of the song stands on the strip. Six cells when a bar has three beats, half as many on a
short strip. In a break the last pattern fades over about two bars.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    bar_position, beats_per_bar   fallback: the beat counter in fours
    kick, snare                   fallback: even and odd trusted beats
    drums_level                   fallback: the high third of the spectrum

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
import math

import numpy as np

from research.choreography.kit import WHITE, KitMode, clamp


class Groove_loop_mode(KitMode):
    """Groove Loop: the drum pattern, written on the strip. Lead: beat. Secondary: level."""

    LEAD: str = "beat"
    SECONDARY: tuple = ("level",)

    def setup(self) -> None:
        self._per_beat = 2 if self.nb_of_leds >= 60 else 1
        self._kick = np.zeros(8)
        self._snare = np.zeros(8)
        self._cell = 0
        self._since_hit = 0.0

    def draw(self, dt: float) -> None:
        ears = self.ears
        beats = 3 if ears.slot("beats_per_bar") == 3.0 else 4
        cells = beats * self._per_beat
        position = ears.slot("bar_position")
        if not position:                                    # empty, or 0 = the bar is not known
            position = 1 + int(getattr(self.listener, "beat_count", 0) or 0) % beats
        phase = clamp(float(getattr(self.listener, "beat_phase", 0.0) or 0.0), 0.0, 0.999)
        where = ((position - 1.0) % beats) + phase          # beats since the start of the bar
        cell = int(where * self._per_beat + 0.5) % cells    # a hit a little early still belongs to its cell
        if cell != self._cell:
            self._cell = cell
            self._kick[cell] = self._snare[cell] = 0.0
        self._since_hit += dt
        strength = 0.55 + 0.45 * ears.level("drums_level", "high")
        if ears.kick > 0.0 or ears.snare > 0.0:
            self._since_hit = 0.0
        if ears.kick > 0.0:
            self._kick[cell] = strength
        if ears.snare > 0.0:
            self._snare[cell] = strength
        if self._since_hit > 1.5:
            fade = math.exp(-dt / 2.0)
            np.multiply(self._kick, fade, out=self._kick)
            np.multiply(self._snare, fade, out=self._snare)

        width = 1.0 / cells
        gap = max(0.12 * width, self.led)
        for i in range(cells):                              # at most eight cells: not a loop over LEDs
            lo, hi = i * width + gap, (i + 1) * width - gap
            fresh = 1.0 if i == cell else 0.65
            if self._snare[i] > 0.05:                       # both together: the snare on top half, the kick below
                middle = 0.5 * (lo + hi) if self._kick[i] > 0.05 else lo
                self.bar(self.u, middle, hi, self.mood_colors[1], fresh * self._snare[i])
                hi = middle
            if self._kick[i] > 0.05:
                self.bar(self.u, lo, hi, self.mood_colors[0], fresh * self._kick[i])
            elif self._snare[i] <= 0.05:
                self.spot(self.u, (i + 0.5) * width, 0.1 * width, self.mood_colors[3], 0.35)
        self.spot(self.u, (where + 0.5 / self._per_beat) % beats / beats, 1.5 * self.led, WHITE, 0.7)
