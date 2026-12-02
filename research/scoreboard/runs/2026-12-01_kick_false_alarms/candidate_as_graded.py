"""
research/experiments/models/KickDecayAudioAnalyzer.py - Candidate of the music lab: a kick must die away.

Run research/scoreboard/runs/2026-12-01_kick_false_alarms (work list M10).

Production's kick finder (music/BandKickSignals.py) takes a peak of the kick stream for a kick when it stands above its
recent average, reaches half of the recent loud peaks and comes in good part from the lowest band. Bass notes pass
these tests too. A kick drum dies away within a fraction of a second; a bass note keeps sounding. So each kick that
passes production's tests is held for DECAY_AFTER_S, then kept only if the level of the three lowest bands has fallen
to at most DECAY_MAX of its level at the peak (the larger of the peak tick and the next one).

The kick keeps its time and strength; only its confirmation waits 150 ms, absorbed by the 5 s look-ahead. Everything
built on the kick times (`kick`, `kick_present`, `no_beat`) uses the confirmed kicks. The refractory time counts from
the last kick that passed production's tests, as it must be decided before the decay is known.

Real-time (AXIOM-02): a ring of PENDING held kicks created in __init__, scalar maths per tick.
"""
from __future__ import annotations

from typing import Any, Sequence

import numpy as np

from music.BandKickSignals import (KICK_AVERAGE_S, KICK_LOW_SHARE, KICK_LOW_WEIGHT, KICK_OVER_AVERAGE,
                                   KICK_PEAK_FALL_S, KICK_QUEUE, KICK_REFRACTORY_S, KICK_SHARE_OF_PEAK,
                                   BandKickSignals)
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

DECAY_AFTER_S: float = 0.15   # look at the low level this long after the peak (9 ticks at 60 a second)
DECAY_MAX: float = 0.7        # ...it must have fallen to at most this share of its level at the peak
N_LOW: int = 3                # the three lowest bands
PENDING: int = 8              # held kicks (at most 2 fit in 150 ms with a refractory time of 90 ms)


class DecayBandKickSignals(BandKickSignals):
    """Production's band levels and kick finder, plus the decay test on each kick."""

    def __init__(self, nb_bands: int, lookahead_seconds: float) -> None:
        self._p_t = np.zeros(PENDING, dtype=np.float64)      # time of each held kick
        self._p_row = np.zeros(PENDING, dtype=np.int64)      # its row in the delay line
        self._p_str = np.zeros(PENDING, dtype=np.float64)    # its strength
        self._p_low = np.zeros(PENDING, dtype=np.float64)    # low level at its peak
        super().__init__(nb_bands, lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        self._p_t.fill(0.0); self._p_row.fill(0); self._p_str.fill(0.0); self._p_low.fill(0.0)
        self._p_r = self._p_n = 0               # read index and count of held kicks
        self._low_level_prev = 0.0               # low level one tick ago

    def _measure(self, now: float, dt: float, bands: Sequence[float], y: float, low_rise: float) -> None:
        w, v = self._ring_w, self._ring_v
        self._ring_t[w] = now
        v[w, 0] = self._level(0, 0, self._n_bass, dt, bands)
        v[w, 1] = self._level(1, self._n_bass, self._n_mid, dt, bands)
        v[w, 2] = self._level(2, self._n_mid, self.nb_bands, dt, bands)
        v[w, 3] = 0.0
        low_level = 0.0
        for b in range(min(N_LOW, len(bands))):
            low_level += float(bands[b])

        # production's tests on the previous tick (one tick late, absorbed by the look-ahead); the kick is held
        prev, prev2 = self._k_prev, self._k_prev2
        self._k_avg += min(1.0, dt / KICK_AVERAGE_S) * (y - self._k_avg)
        self._k_peak = max(y, self._k_peak * 0.5 ** (dt / KICK_PEAK_FALL_S))
        t_prev = now - dt
        if (prev > prev2 and prev >= y and prev > KICK_OVER_AVERAGE * self._k_avg
                and prev > KICK_SHARE_OF_PEAK * self._k_peak and t_prev - self._k_last_time >= KICK_REFRACTORY_S
                and KICK_LOW_WEIGHT * self._low_prev >= KICK_LOW_SHARE * prev and self._ring_n > 0):
            if self._p_n == PENDING:                       # cannot happen at 60 ticks a second; drop the oldest
                self._p_r = (self._p_r + 1) % PENDING
                self._p_n -= 1
            i = (self._p_r + self._p_n) % PENDING
            self._p_t[i] = t_prev
            self._p_row[i] = (w - 1) % self._cap
            self._p_str[i] = min(1.0, prev / max(1e-9, self._k_peak))
            self._p_low[i] = max(self._low_level_prev, low_level)
            self._p_n += 1
            self._k_last_time = t_prev
        self._k_prev2, self._k_prev = prev, y
        self._low_prev = low_rise

        # decay test on the held kicks old enough
        while self._p_n > 0 and now - self._p_t[self._p_r] >= DECAY_AFTER_S - 0.25 * dt:
            r = self._p_r
            if low_level <= DECAY_MAX * max(1e-9, self._p_low[r]):
                v[self._p_row[r], 3] = self._p_str[r]
                self._k_times[self._k_count % KICK_QUEUE] = self._p_t[r]
                self._k_count += 1
            self._p_r = (r + 1) % PENDING
            self._p_n -= 1
        self._low_level_prev = low_level

        self._ring_w = (w + 1) % self._cap
        if self._ring_n < self._cap:
            self._ring_n += 1
        else:
            self._ring_r = (self._ring_r + 1) % self._cap


class KickDecayAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer whose kick finder also asks a kick to die away within 150 ms."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._band_kick = DecayBandKickSignals(self.nb_bands, self.lookahead_seconds)
