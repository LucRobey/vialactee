"""
research/choreography/candidates/Stalagmites_snare_late_mode.py - Stalagmites_snare_mode as it would be with live sound.
Lead: transient
Secondary: spectrum

One idea: the same show as Stalagmites_snare_mode, with each snare 83 ms late, to see whether the eye minds.

With live sound (no look-ahead) music/SnareSignal.py writes each hit 5 ticks after it is heard. The lab plays with the
look-ahead, so this class holds the snare back 5 frames of 1/60 s. For the lab only: never to be promoted.

Signals read from listener.signals: snare (fallback: the rise from 1.8 to 5 kHz, as in Stalagmites).
None of these signals is rated by the owner yet.
"""
from research.choreography.candidates.Stalagmites_snare_mode import Stalagmites_snare_mode

LATE_FRAMES: int = 5


class Stalagmites_snare_late_mode(Stalagmites_snare_mode):
    """
    Stalagmites_snare_mode, each snare 83 ms late.
    Lead: transient
    Secondary: spectrum
    """

    def __init__(self, *args, **kwargs) -> None:
        self._held = [None] * LATE_FRAMES
        self._at = 0
        super().__init__(*args, **kwargs)

    def on_reset(self) -> None:
        super().on_reset()
        self._held[:] = [None] * LATE_FRAMES
        self._at = 0

    def heard_snare(self):
        old = self._held[self._at]
        self._held[self._at] = super().heard_snare()
        self._at = (self._at + 1) % LATE_FRAMES
        return old
