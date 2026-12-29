"""
core/CalmLook.py - What the lamps show when there is no music.

A slow swell in the first two colours of the mood travels through the chandelier, dim, one breath every BREATH_S.
It covers the show over FADE_S when `listener.sound_heard` turns false and uncovers it the same way when the music is
back. A strip that is Off stays dark. The effects keep running underneath, so the show returns at once and nothing has to be restarted.

- CalmLook:  one for the installation: how much of the show is covered, and the clock of the swell.
- CalmLayer: one per segment, called by core/Segment.py just before the picture leaves.

AXIOM-02: every array is made once.
"""
import math
from typing import Optional

import numpy as np

from modes.Mode import Mode

FADE_S = 0.8
BREATH_S = 9.0
LOW, HIGH = 0.12, 0.36      # share of the mood colour's full light
WAVES = 0.7                 # how many swells fit across the installation


class CalmLook:
    def __init__(self, room_size: float) -> None:
        self.cover: float = 0.0         # 0: the show, 1: the calm look
        self.angle: float = 0.0
        self.step: float = 0.0          # how far one frame goes in a fade
        self._way: float = 0.0
        self._size = max(1e-6, float(room_size))
        self._heard = True

    def advance(self, dt: float, heard: bool) -> bool:
        """Once per frame, before the segments draw. Returns True when the music has just gone or come back."""
        changed, self._heard = heard != self._heard, heard
        step = self.step = dt / FADE_S
        self._way = max(0.0, self._way - step) if heard else min(1.0, self._way + step)
        self.cover = 0.5 - 0.5 * math.cos(math.pi * self._way)
        self.angle = (self.angle + 2.0 * math.pi * dt / BREATH_S) % (2.0 * math.pi)
        return changed

    def layer(self, nb_of_leds: int, coords: Optional[np.ndarray]) -> "CalmLayer":
        if coords is None or len(coords) != nb_of_leds:
            place = np.linspace(0.0, 1.0, nb_of_leds)
        else:
            place = (coords[:, 0] + coords[:, 1]) / self._size
        return CalmLayer(self, 2.0 * math.pi * WAVES * place)


class CalmLayer:
    def __init__(self, look: CalmLook, phase: np.ndarray) -> None:
        n = len(phase)
        self._look = look
        self._lit = 1.0                 # 0 on a strip that is Off: silence does not light it
        self._phase = phase.reshape(n, 1)
        self._swell = np.zeros((n, 1))
        self._colour = np.zeros((n, 3))
        self._part = np.zeros((n, 3))

    @property
    def showing(self) -> bool:
        return self._look.cover * self._lit > 0.0

    def follow(self, off: bool) -> None:
        """Once per frame, before `showing`. A strip that is turned off or on in a silence fades too."""
        step = self._look.step if self._look.cover > 0.0 else 1.0
        self._lit = max(0.0, self._lit - step) if off else min(1.0, self._lit + step)

    def mix(self, picture: np.ndarray, reverse: bool) -> np.ndarray:
        """The picture with the calm look over it. `reverse`: the picture runs from the segment's last LED to its first."""
        swell, colour, part, cover = self._swell, self._colour, self._part, self._look.cover * self._lit
        np.subtract(self._phase, self._look.angle, out=swell)
        np.sin(swell, out=swell)
        swell *= 0.5
        swell += 0.5                                                    # 0..1 along the segment
        np.multiply(1.0 - swell, Mode._mood_colors[1], out=colour)
        np.multiply(swell, Mode._mood_colors[0], out=part)
        colour += part
        swell *= HIGH - LOW
        swell += LOW
        colour *= swell
        colour *= cover
        np.multiply(picture, 1.0 - cover, out=part)
        part += colour[::-1] if reverse else colour
        return part
