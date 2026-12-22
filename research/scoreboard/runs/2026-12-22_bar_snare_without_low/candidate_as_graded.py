"""Candidate of run 2026-12-22_bar_snare_without_low (work list M31): a kick with a hat is not a snare.

Production's bar counter (music/BarPositionSignal.py) reads a strong middle and treble hit as a snare, which speaks for
beats 2 and 4. Where the kick itself is bright, or a hat falls with it, that hit is on 1 and 3. Here the low hit of the
same beat is taken off the snare evidence, which is then softly limited:

    B0 = z_mid + 0.5 z_high - LOW_OFF * max(0, z_low)
    B  = LIMIT * tanh(B0 / LIMIT)

z is "how unusual for this song" as in production. Everything else is production's.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.BarPositionSignal import CLIP, W_CHG, W_HIGH, W_LOW, W_MID, W_NOTES, BarPositionSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

LOW_OFF: float = 1.0    # how much of an unusually strong low hit is taken off the snare
LIMIT: float = 1.5      # the snare evidence of one beat never passes this


class SnareBarSignal(BarPositionSignal):
    """BarPositionSignal with a snare evidence that leaves the kick out."""

    def _evidence(self) -> None:
        z, f, e = self._z, self._feat, self._e
        z_low = z[0].z(f[0])
        back = W_MID * z[1].z(f[1]) + W_HIGH * z[2].z(f[2]) - LOW_OFF * max(0.0, z_low)
        back = LIMIT * math.tanh(back / LIMIT)
        chg = W_CHG * z[3].z(f[3])
        if self._notes >= 0.0:
            chg += W_NOTES * self._nz.z(self._notes)
        low = W_LOW * z_low
        e[0], e[1], e[2], e[3] = -back + chg + low, back, -back - chg, back
        np.clip(e, -CLIP, CLIP, out=e)


class SnareBarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer whose bar count does not take a kick with a hat for a snare (M31)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._bar_position = SnareBarSignal(self.lookahead_seconds)
