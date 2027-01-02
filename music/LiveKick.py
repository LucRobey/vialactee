"""
music/LiveKick.py - `kick` and `kick_present` when the sound is live: the next kick is guessed ahead of time.

music/BandKickSignals.py confirms a kick 0.15 s after its peak and writes it when the speakers play it, look-ahead seconds
later. With live sound there is no look-ahead: the moment has passed, so until 2026-12-29 `kick` stayed 0 and
`kick_present` stayed false for the whole evening, and the effects that wait for the kick stayed weak. Answering the sound
of a kick would light it 0.15 s late (0.3 s once confirmed), over the 50 ms of AXIOM-05, so this class guesses, like
music/LiveBeatPlanner.py. MultiBandOnsetAudioAnalyzer uses it when the look-ahead is under LIVE_BELOW_S, through
`make_band_kick()`. With the 5 s look-ahead nothing changes.

    kick           drummers repeat themselves. Each confirmed kick gets a place, counted in beats, from the beats of
                   LiveBeatPlanner. For the instant the lamps will show now, the class looks LAGS beats back: when at least
                   AGREE of these places held a kick, one is lit, with their mean strength. No guess once the last kick
                   heard is more than ALIVE_BEATS old, so a break stops the kicks after about three beats.
    kick_present   the last kick heard is at most KICK_GAP_S old, and the last STEADY kicks fell within STEADY_S.

What it cannot do: the first kicks of a song or after a long break come before anything can be guessed, a fill played once
is missed, and without a beat to count there is no kick.

The other values of BandKickSignals (levels, `no_beat`, `kick_count`, `kick_time`) are unchanged. Scores:
research/scoreboard/live_kick.py. Real-time (AXIOM-02): fixed-size arrays made in __init__, scalar maths per tick.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple

import numpy as np

from music.BandKickSignals import KICK_GAP_S, KICK_QUEUE, BandKickSignals
from music.LiveBeatPlanner import LIVE_BELOW_S

# Chosen on the ten open tracks (research/scoreboard/split.json), work_history/2026-12-29_live_kick.md.
LAGS = (2, 4, 8, 16)           # beats back: half a bar, one bar, two bars, four bars
AGREE: int = 2                 # this many of them must have held a kick
NEAR_S: float = 0.045          # a kick this close to the place counts
ALIVE_BEATS: float = 3.0       # no guess when the last kick heard is older
MIN_GAP_BEATS: float = 0.2     # two guesses are at least this far apart...
MIN_GAP_S: float = 0.1         # ...and at least this long
HALF_TICK_S: float = 0.5 / 60
STEADY: int = 3
STEADY_S: float = 4.0
BEATS: int = 48                # beats remembered, to place a kick among them
NEW_COUNT_S: float = 4.0       # no beat for this long: the count jumps by NEW_COUNT, so older kicks no longer vote
NEW_COUNT: int = 64


def make_band_kick(nb_bands: int, lookahead_seconds: float) -> BandKickSignals:
    """The kick finder for this look-ahead: guessing ahead when the sound is live, reading ahead otherwise."""
    return (LiveKick if float(lookahead_seconds) < LIVE_BELOW_S else BandKickSignals)(nb_bands, lookahead_seconds)


class LiveKick(BandKickSignals):
    """BandKickSignals whose `kick` and `kick_present` come from past kicks only."""

    alive_beats: float = ALIVE_BEATS

    def __init__(self, nb_bands: int, lookahead_seconds: float) -> None:
        self._beat_t: np.ndarray = np.zeros(BEATS)                      # beats played: time...
        self._beat_x: np.ndarray = np.zeros(BEATS)                      # ...and number
        self._x: np.ndarray = np.zeros(KICK_QUEUE)                      # place of each kick, in beats
        self._at = [0] * len(LAGS)                                      # the last kick before each place looked at
        super().__init__(nb_bands, lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        for a in (self._beat_t, self._beat_x, self._x):
            a.fill(0.0)
        self._beats = 0                                                 # beats taken so far
        self._first = self._placed = 0                                  # first kick with a place, kicks placed so far
        for i in range(len(LAGS)):
            self._at[i] = 0
        self._lit_x = self._lit_t = -1e9                                # the last kick lit

    def update_from(self, analyzer: Any, now: float, dt: float) -> None:
        super().update_from(analyzer, now, dt)
        self.guess_from(analyzer, now)

    def next_hit(self, analyzer: Any, now: float) -> Optional[Tuple[float, float]]:
        """The instant of the music a light sent now will show, and the strength of the hit to light then (0.0 for none), from
        the hits confirmed so far and the beats of LiveBeatPlanner. None without that planner. Once per tick."""
        planner = analyzer._beats
        if not hasattr(planner, "_lead"):
            return None
        delay = float(getattr(analyzer.ingestion, "dynamic_audio_latency", 0.0))     # age of the sound heard now
        period = 60.0 / max(30.0, planner.bpm)
        if analyzer.is_beat:
            self._take_beat(planner._last_fired, period)
        while self._placed < self._k_count:
            self._place(self.kick_time(self._placed) - delay, period)
        light = now - delay + planner._lead                             # the instant of the music a light sent now will show
        known = self._beats > 0 and planner.next_in is not None
        return light, self._guess(light, period) if known else 0.0

    def guess_from(self, analyzer: Any, now: float) -> None:
        """Write `kick` and `kick_present`."""
        sig = analyzer.signals
        hit = self.next_hit(analyzer, now) if sig is not None else None
        if hit is None:
            return
        light, sig.kick = hit
        delay = float(getattr(analyzer.ingestion, "dynamic_audio_latency", 0.0))
        n = self._k_count
        sig.kick_present = bool(n >= STEADY and light - (self.kick_time(n - 1) - delay) <= KICK_GAP_S
                                and light - (self.kick_time(n - STEADY) - delay) <= STEADY_S)

    def _take_beat(self, t: float, period: float) -> None:
        """A beat was played: it is one more than the last, or several when some were left out."""
        x = 0.0
        if self._beats:
            i = (self._beats - 1) % BEATS
            gap = t - self._beat_t[i]
            x = self._beat_x[i] + (max(1, round(gap / period)) if gap < NEW_COUNT_S else NEW_COUNT)
        self._beat_t[self._beats % BEATS], self._beat_x[self._beats % BEATS] = t, x
        self._beats += 1

    def _place(self, t: float, period: float) -> None:
        """Give the next confirmed kick its place among the beats."""
        k = self._placed
        self._placed += 1
        if not self._beats:
            self._first = self._placed                                  # no beat to count from
            return
        oldest = max(0, self._beats - BEATS)
        i = self._beats - 1
        while i > oldest and self._beat_t[i % BEATS] > t:
            i -= 1
        t0, x0 = self._beat_t[i % BEATS], self._beat_x[i % BEATS]
        if i + 1 < self._beats and self._beat_t[(i + 1) % BEATS] > t0:  # between two beats
            j = (i + 1) % BEATS
            self._x[k % KICK_QUEUE] = x0 + (t - t0) / (self._beat_t[j] - t0) * (self._beat_x[j] - x0)
        else:
            self._x[k % KICK_QUEUE] = x0 + (t - t0) / period

    def _guess(self, light: float, period: float) -> float:
        """Strength of the kick to light now, 0.0 for none."""
        n = self._placed
        oldest = max(self._first, n - KICK_QUEUE)
        if n <= oldest:
            return 0.0
        i = (self._beats - 1) % BEATS
        x = self._beat_x[i] + (light - self._beat_t[i]) / period
        if x - self._x[(n - 1) % KICK_QUEUE] > self.alive_beats or abs(x - self._lit_x) < MIN_GAP_BEATS or light - self._lit_t < MIN_GAP_S:
            return 0.0
        votes, off, strength = 0, 0.0, 0.0
        for i, lag in enumerate(LAGS):
            j, place = min(max(self._at[i], oldest), n - 1), x - lag
            while j + 1 < n and self._x[(j + 1) % KICK_QUEUE] <= place:
                j += 1
            while j > oldest and self._x[j % KICK_QUEUE] > place:
                j -= 1                                                  # now the last kick before the place...
            self._at[i] = j
            d = float(self._x[j % KICK_QUEUE]) - place
            if j + 1 < n and abs(self._x[(j + 1) % KICK_QUEUE] - place) < abs(d):
                j += 1                                                  # ...or the one after it, when it is nearer
                d = float(self._x[j % KICK_QUEUE]) - place
            if abs(d) * period <= NEAR_S:
                votes += 1
                off += d
                strength += float(self._k_strength[j % KICK_QUEUE])
        if votes < AGREE or off / votes * period > HALF_TICK_S:         # too few, or the middle of the places is still to come
            return 0.0
        self._lit_x, self._lit_t = x, light
        return max(1e-3, strength / votes)
