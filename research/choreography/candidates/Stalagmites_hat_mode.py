"""
research/choreography/candidates/Stalagmites_hat_mode.py - Stalagmites with its canopy sparkling on the heard hi-hat.
Lead: transient
Secondary: spectrum

One idea: the same show as Stalagmites, but the canopy sparkles when the analyzer hears a hi-hat, not on any rise over 6.5 kHz.

Everything else is the installation's mode, unchanged: this class only replaces the onset strength of the high range. With s the strength
of the hit (0..1), the range is given a value over the mode's own threshold, so a soft hi-hat lights few cells and a loud one many:

    x = SPARK_ONSET + (1 - SPARK_ONSET) * s

Signals read from listener.signals (docs/contracts/music_analyzer_contract.md, section 6):
None of these signals is rated by the owner yet.

    hat    fallback when the slot is empty: the rise over 6.5 kHz, as in Stalagmites

A lab candidate: it is not registered and never runs on the installation. No array is created per frame.
"""
from modes.Stalagmites_mode import SPARK_ONSET, Stalagmites_mode


class Stalagmites_hat_mode(Stalagmites_mode):
    """
    Stalagmites, its canopy sparkling on the hi-hat the analyzer hears.
    Lead: transient
    Secondary: spectrum
    """

    def _onset_strengths(self, dt: float) -> None:
        super()._onset_strengths(dt)
        s = getattr(getattr(self.listener, "signals", None), "hat", None)
        if s is not None:
            s = min(1.0, float(s))
            self._r_air.fill(SPARK_ONSET + (1.0 - SPARK_ONSET) * s if s > 0.0 else 0.0)
