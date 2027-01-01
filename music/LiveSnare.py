"""
music/LiveSnare.py - `snare` when the sound is live: the next snare is guessed ahead of time.

music/SnareSignal.py writes a hit 5 ticks after it was heard. With live sound the age of the sound and the delay of the lamps add
to that, and the light of a snare came about 0.2 s after the drum (AXIOM-05 allows 50 ms). This class guesses instead, with the
rule of music/LiveKick.py: each snare heard gets a place among the beats, and one is lit when at least two of the places 2, 4, 8
and 16 beats back held a snare. MultiBandOnsetAudioAnalyzer uses it when the look-ahead is under LIVE_BELOW_S, through
`make_snare()`. With the 5 s look-ahead nothing changes.

    snare   strength of the hit to light now, 0..1, on one tick only; 0.0 otherwise

What it cannot do: the first snares of a song or after a pause, a fill played once, and a snare without a beat to count. Those are
not lit at all: late, they would fall between the beats.

The network, its memory (read by music/HatSignal.py) and its hits are those of SnareSignal. Scores:
research/scoreboard/live_signals.py. Owner approved 2027-01-01. Real-time (AXIOM-02): fixed-size arrays made in __init__.
"""
from __future__ import annotations

from typing import Any

from music.BandKickSignals import KICK_QUEUE
from music.LiveBeatPlanner import LIVE_BELOW_S
from music.LiveKick import LiveKick
from music.SnareSignal import QUEUE, SnareSignal


class _Snares(LiveKick):
    """The guesser of LiveKick, fed with snares."""

    alive_beats = 4.4              # a snare comes every two beats, or every four: wait a little longer than for a kick

    def heard(self, t: float, strength: float) -> None:
        self._k_times[self._k_count % KICK_QUEUE], self._k_strength[self._k_count % KICK_QUEUE] = t, strength
        self._k_count += 1


class LiveSnare(SnareSignal):
    """SnareSignal whose slot is guessed from past snares."""

    def __init__(self, nb_bands: int, lookahead_seconds: float) -> None:
        self._guesser = _Snares(nb_bands, lookahead_seconds)
        super().__init__(nb_bands, lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        self._guesser.reset()
        self._read = 0                  # snares handed to the guesser

    def update_from(self, analyzer: Any, now: float, dt: float) -> None:
        super().update_from(analyzer, now, dt)
        sig = analyzer.signals
        if not self.available or sig is None:
            return
        while self._read < self._w:
            self._guesser.heard(float(self._q_t[self._read % QUEUE]), float(self._q_s[self._read % QUEUE]))
            self._read += 1
        hit = self._guesser.next_hit(analyzer, now)
        if hit is not None:
            sig.snare = hit[1]


def make_snare(nb_bands: int, lookahead_seconds: float) -> SnareSignal:
    """The snare for this look-ahead: guessed ahead when the sound is live, read ahead otherwise."""
    return (LiveSnare if float(lookahead_seconds) < LIVE_BELOW_S else SnareSignal)(nb_bands, lookahead_seconds)
