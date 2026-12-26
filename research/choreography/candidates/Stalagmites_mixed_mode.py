"""
research/choreography/candidates/Stalagmites_mixed_mode.py - Stalagmites, its real snares standing out.
Lead: transient
Secondary: spectrum

One idea: every sharp sound still moves the blue bars, as today, but only a heard snare throws them far enough to strike the rung.

With s the strength of the heard snare (0..1) and t the throw of today's rule, the bar is thrown to max(s, OTHERS * t). OTHERS is
under RUNG_ON (0.75), so only a snare strikes the rung.

Signals read from listener.signals: snare (fallback when the slot is empty: today's rule at full height).
None of these signals is rated by the owner yet.

A lab candidate: it is not registered and never runs on the installation. No array is created per frame.
"""
from modes.Stalagmites_mode import SNAP_CURVE, SNAP_GATE, Stalagmites_mode

OTHERS: float = 0.5      # how far a sharp sound that is not a snare throws the bar


class Stalagmites_mixed_mode(Stalagmites_mode):
    """
    Stalagmites: every sharp sound moves the blue bars, the snares throw them all the way.
    Lead: transient
    Secondary: spectrum
    """

    def _onset_strengths(self, dt: float) -> None:
        super()._onset_strengths(dt)
        s = getattr(getattr(self.listener, "signals", None), "snare", None)
        if s is None:
            return
        t = (max(0.0, float(self._r_snap.max()) - SNAP_GATE) / (1.0 - SNAP_GATE)) ** SNAP_CURVE
        throw = min(1.0, max(float(s), OTHERS * t))
        self._r_snap.fill(SNAP_GATE + (1.0 - SNAP_GATE) * throw ** (1.0 / SNAP_CURVE) if throw > 0.0 else 0.0)
