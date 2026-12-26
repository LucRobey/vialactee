"""
research/choreography/candidates/Stalagmites_snare_mode.py - Stalagmites with its blue bar thrown by the heard snare.
Lead: transient
Secondary: spectrum

One idea: the same show as Stalagmites, but the blue bars fall when the analyzer hears a snare, not on any rise from 1.8 to 5 kHz.

Everything else is the installation's mode, unchanged: this class only replaces the onset strength of the snare range.
With s the strength of the hit (0..1), the range is given the value that makes the mode's own formula return s:

    tchak = gain * ((x - SNAP_GATE) / (1 - SNAP_GATE)) ** SNAP_CURVE    so    x = SNAP_GATE + (1 - SNAP_GATE) * s ** (1 / SNAP_CURVE)

Signals read from listener.signals (docs/contracts/music_analyzer_contract.md, section 6):
None of these signals is rated by the owner yet.

    snare    fallback when the slot is empty: the rise from 1.8 to 5 kHz, as in Stalagmites

A lab candidate: it is not registered and never runs on the installation. No array is created per frame.
"""
from modes.Stalagmites_mode import SNAP_CURVE, SNAP_GATE, Stalagmites_mode


class Stalagmites_snare_mode(Stalagmites_mode):
    """
    Stalagmites, its blue bars thrown by the snare the analyzer hears.
    Lead: transient
    Secondary: spectrum
    """

    def heard_snare(self):
        """Strength of the snare on this frame, None when the analyzer does not know."""
        return getattr(getattr(self.listener, "signals", None), "snare", None)

    def _onset_strengths(self, dt: float) -> None:
        super()._onset_strengths(dt)
        s = self.heard_snare()
        if s is not None:
            s = min(1.0, float(s))
            self._r_snap.fill(SNAP_GATE + (1.0 - SNAP_GATE) * s ** (1.0 / SNAP_CURVE) if s > 0.0 else 0.0)
