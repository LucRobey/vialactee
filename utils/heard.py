"""
utils/heard.py - What the analyzer heard, in a form a mode can draw with.

Signals read from listener.signals: kick, kick_present, no_beat. None of these signals is rated by the owner yet
(docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

One `Heard` per mode instance, `update()` once per frame. Fallback: while `kick` is empty (`None`), `knows` is
False, `pulse(x)` returns `x` unchanged and every other value stays neutral, so a mode behaves exactly as it did
before it listened to the record. No array is created (AXIOM-02).
"""
import math
from typing import Any, Optional

import numpy as np

KICK_DECAY_S: float = 0.14      # the punch envelope falls to a third in this long
PUNCH_GAP_S: float = 0.34       # between two punches: never more than three starts in one second
BREAK_PULSE: float = 0.40       # share of it left while the beat goes on without the kick
NO_BEAT_BREATH: float = 0.35    # with no pulse to follow: this much of the loudness, steady
SWITCH_RATE_HZ: float = 3.0     # how fast the look follows the kick or the beat leaving
_NUMBERS = (bool, int, float, np.bool_, np.number)


def _read(signals: Any, name: str) -> Optional[float]:
    value = getattr(signals, name, None)
    return float(value) if isinstance(value, _NUMBERS) else None


class Heard:
    """The heard kick of one mode instance.

    knows       the analyzer fills `kick`; False = use the mode's own triggers
    hit         a kick starts a punch on this frame (at least PUNCH_GAP_S after the previous one; a kick that
                comes sooner is ignored: on some songs the detector hears pairs 0.1 s apart)
    strength    strength of that kick, 0..1 (0.0 when no hit)
    env         punch envelope: jumps on a hit, falls in about a tenth of a second
    drumless    the kick is away (`kick_present` false, or no pulse at all)
    no_beat     there is no pulse to follow
    here, beat  the two states above as 0..1, eased both ways so that a state that flickers does not make the
                light jump; a heard kick brings `here` back at once
    """

    __slots__ = ("_mode", "knows", "hit", "strength", "env", "drumless", "no_beat", "here", "beat", "_since_hit")

    def __init__(self, mode: Any) -> None:
        self._mode = mode
        self.reset()

    def reset(self) -> None:
        self.knows = self.hit = self.drumless = self.no_beat = False
        self.strength = self.env = 0.0
        self.here = self.beat = 1.0
        self._since_hit = 10.0

    def update(self) -> None:
        """Read the record for this frame. Call exactly once per frame."""
        mode = self._mode
        dt = mode.dt
        signals = getattr(mode.listener, "signals", None)
        kick = _read(signals, "kick")
        if kick is None:
            if self.knows:
                self.reset()
            return
        self.knows = True
        self.no_beat = bool(_read(signals, "no_beat"))
        present = _read(signals, "kick_present")
        self.drumless = self.no_beat or (present is not None and not present)

        self._since_hit += dt
        self.env *= math.exp(-dt / KICK_DECAY_S)
        self.hit = kick > 0.0 and self._since_hit >= PUNCH_GAP_S
        self.strength = min(1.0, kick) if self.hit else 0.0
        if self.hit:
            self._since_hit = 0.0
            self.env = max(self.env, 0.5 + 0.5 * self.strength)

        ease = mode.alpha(SWITCH_RATE_HZ)
        if self.hit and not self.drumless:
            self.here = 1.0
        else:
            self.here += ease * ((0.0 if self.drumless else 1.0) - self.here)
        self.beat += ease * ((0.0 if self.no_beat else 1.0) - self.beat)

    def pulse(self, tracker_pulse: float) -> float:
        """The pump of a mode that followed `Mode.beat_pulse()`, now led by the heard kick.

        Kick here: the punch of the heard kick and nothing between two kicks (mixing the tracker's pump back in
        added flashes). Kick away but a beat still there: a softer pump. No beat: no pump, a steady share of the
        loudness.
        """
        if not self.knows:
            return tracker_pulse
        ctx = getattr(self._mode.listener, "context", None)
        if ctx is not None and getattr(ctx, "is_silent", False):
            return 0.0
        loud = float(getattr(ctx, "energy", 0.0)) if ctx is not None else 0.0
        without = self.beat * BREAK_PULSE * tracker_pulse + (1.0 - self.beat) * NO_BEAT_BREATH * loud
        return max(0.0, min(1.0, self.here * self.env + (1.0 - self.here) * without))
