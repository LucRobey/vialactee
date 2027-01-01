"""
music/LiveBreakdown.py - `breakdown` when the sound is live: the deep sound says sooner that the kick has left, and that it is back.

music/BreakdownSignal.py counts 4 s without a steady kick, and a kick is steady once four of them have come. With the look-ahead
all that is known in advance. With live sound the break was reported 4 s after the last kick and its end about 2 s after the return.
A kick also fills the lowest octave (`band_sub`, under 60 Hz), and that is heard at once. MultiBandOnsetAudioAnalyzer uses this
class when the look-ahead is under LIVE_BELOW_S, through `make_breakdown()`. With the 5 s look-ahead nothing changes.

With high = the strongest recent band_sub (it fades over FADE_S), the sound is "deep" while band_sub > DEEP * high and drums_level > DRUMS:

    on     no steady kick for KICK_GONE_S and nothing deep for QUIET_S; or no steady kick for GAP_S, as before
    off    something deep again after LONG_S without any, or the third deep hit within HITS_S, or a steady kick

- a lone deep hit more than LONG_S into a break is taken for the return at first; with no other within PROVE_S the break goes on;
- in a song whose bass holds the lowest octave all along, this is the rule of BreakdownSignal;
- never on while the music is silent.

Settings chosen on the ten open songs. Scores: research/scoreboard/live_signals.py. Owner approved 2027-01-01.
Real-time (AXIOM-02): scalar maths per tick, no array created.
"""
from __future__ import annotations

import math
from typing import Any

from music.BreakdownSignal import GAP_S, BreakdownSignal
from music.LiveBeatPlanner import LIVE_BELOW_S

DEEP: float = 0.7
DRUMS: float = 0.6
HIGH_MIN: float = 0.5          # a song whose lowest octave never gets this strong has no deep kick to follow
FADE_S: float = 40.0
KICK_GONE_S: float = 2.2
QUIET_S: float = 1.6
LONG_S: float = 9.0
HITS_S: float = 2.0
PROVE_S: float = 1.1           # a kick every beat at 55 beats a minute


class LiveBreakdown(BreakdownSignal):
    """BreakdownSignal that also follows the deep sound of the kick."""

    def reset(self) -> None:
        super().reset()
        self._away = False
        self._away_at = 0.0
        self._high = self._quiet = 0.0
        self._was_deep = False
        self._hit = self._hit_before = self._hit_first = -1e9      # the last three deep hits
        self._landed = self._landed_before = -1e9                  # when the kick last came back
        self._alone = False                                        # it came back with one deep hit, no other since

    def update(self, now: float, dt: float, kicks: Any, signals: Any) -> None:
        super().update(now, dt, kicks, signals)
        if signals.breakdown is None:
            return
        sub, drums = float(signals.band_sub or 0.0), signals.drums_level
        self._high = max(sub, self._high * math.exp(-dt / FADE_S))
        deep = self._high > HIGH_MIN and sub > DEEP * self._high and (drums is None or drums > DRUMS)
        hit, self._was_deep = deep and not self._was_deep, deep
        waited = self._quiet
        self._quiet = 0.0 if deep else self._quiet + dt
        if hit:
            self._hit_first, self._hit_before, self._hit = self._hit_before, self._hit, now
        last = max(self._before, self._landed)                     # the last kick known
        if not self._away:
            if self._before >= 0.0 and now - last > KICK_GONE_S and self._quiet > QUIET_S:
                self._away, self._away_at = True, now
            elif self._alone and now - self._hit > PROVE_S:        # one deep hit and nothing after it: still the break
                self._away, self._landed = self._before >= 0.0, self._landed_before
            self._alone = self._alone and not self._away and not hit
        elif hit and (waited > LONG_S or now - self._hit_first < HITS_S) or self._before > self._away_at:
            self._away = False
            self._alone = hit and now - self._hit_first >= HITS_S
            self._landed_before, self._landed = self._landed, now
            last = now
        gone = self._before >= 0.0 and now - last >= GAP_S
        signals.breakdown = bool((self._away or gone) and signals.loudness > 0.0)


def make_breakdown(lookahead_seconds: float) -> BreakdownSignal:
    """The breakdown for this look-ahead."""
    return (LiveBreakdown if float(lookahead_seconds) < LIVE_BELOW_S else BreakdownSignal)(lookahead_seconds)
