"""AttackNoBeatAudioAnalyzer - production model, with a second reason to say "no beat": a low end without attack.

Run 2026-12-08_no_beat_pulse (music lab, M11). Production says "no beat" for an instant when no kick surrounds it
(the kick before and the kick after more than 2 s apart) AND the tempo judge is unsure. The judge stays sure on a
regular intro without drums (Sucker for Pain's piano, 0 s to 24 s), and the kick finder misses kicks in some drum
passages. This candidate keeps the kick condition and accepts a second reason next to the unsure judge:

    attack share  a = (mean rise of the 3 lowest bands) / (mean level of the 3 lowest bands), both over ±1 s
                  (rise of a band on a tick: how much its level went up since the tick before, 0 if it went down)
    raw "no beat" = (kick gap > 2 s) AND (judge confidence < 0.45 OR a < 0.08)

Drums hit the low end and die away, so the low bands rise a lot for the level they hold; held bass, piano or pad
notes hold the level and rise little. The ratio does not depend on the input volume (both parts scale together).

Everything else is production: the same kicks, the same 5 s majority vote, the same delay to speaker time. The
window of ±1 s around the instant decided (2.5 s before the newest audio) ends 1.5 s before the newest audio, so it
fits in the look-ahead. Real-time (AXIOM-02): one ring of fixed size, two running sums, scalar maths per tick.
"""
from __future__ import annotations

from typing import Any, Sequence

import numpy as np

from music.BandKickSignals import (BandKickSignals, KICK_QUEUE, NO_BEAT_KICK_GAP_S, NO_BEAT_UNSURE_BELOW)
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

ATTACK_LOW_BANDS: int = 3           # the level of the three lowest bands (about 20 Hz to 130 Hz)
ATTACK_HALF_WINDOW_S: float = 1.0   # the attack share is measured from 1 s before to 1 s after the instant
ATTACK_BELOW: float = 0.08          # under this share of the low level, the low end has no drum attack


class AttackNoBeatSignals(BandKickSignals):
    """BandKickSignals with the attack share as a second reason for "no beat"."""

    def __init__(self, nb_bands: int, lookahead_seconds: float) -> None:
        self._a_ready = False
        super().__init__(nb_bands, lookahead_seconds)
        self._a_t = np.zeros(self._cap, dtype=np.float64)       # tick time
        self._a_rise = np.zeros(self._cap, dtype=np.float64)    # kick stream of the tick
        self._a_level = np.zeros(self._cap, dtype=np.float64)   # level of the lowest bands of the tick
        self._a_prev = np.zeros(ATTACK_LOW_BANDS, dtype=np.float64)   # level of each lowest band one tick ago
        self._a_ready = True
        self._reset_attack()

    def reset(self) -> None:
        super().reset()
        if self._a_ready:
            self._reset_attack()

    def _reset_attack(self) -> None:
        self._a_t.fill(0.0); self._a_rise.fill(0.0); self._a_level.fill(0.0); self._a_prev.fill(0.0)
        self._a_w = 0                  # next write position
        self._a_n = 0                  # ticks written so far (all time)
        self._a_lo = self._a_hi = 0    # the window holds ticks [lo, hi) (all-time counts)
        self._a_sum_rise = self._a_sum_level = 0.0

    def update(self, now: float, dt: float, bands: Sequence[float], kick_stream: float, low_rise: float, signals: Any,
               confidence: float = 1.0) -> None:
        level = rise = 0.0
        for b in range(min(ATTACK_LOW_BANDS, len(bands))):
            v = float(bands[b])
            level += v
            rise += max(0.0, v - self._a_prev[b])    # the same rise as the analyzer's dE of that band
            self._a_prev[b] = v
        w = self._a_w
        self._a_t[w] = now; self._a_rise[w] = rise; self._a_level[w] = level
        self._a_w = (w + 1) % self._cap
        self._a_n += 1
        super().update(now, dt, bands, kick_stream, low_rise, signals, confidence)

    def _attack_share(self, instant: float, dt: float) -> float:
        """Mean kick stream over mean low level, over the ticks within ATTACK_HALF_WINDOW_S of `instant`."""
        cap, tol = self._cap, 0.5 * dt
        oldest = self._a_n - cap + 1                     # the oldest tick still in the ring
        if self._a_lo < oldest:                          # (only if ticks came much faster than planned)
            self._a_lo = self._a_hi = oldest
            self._a_sum_rise = self._a_sum_level = 0.0
        while self._a_hi < self._a_n and self._a_t[self._a_hi % cap] <= instant + ATTACK_HALF_WINDOW_S + tol:
            i = self._a_hi % cap
            self._a_sum_rise += self._a_rise[i]; self._a_sum_level += self._a_level[i]
            self._a_hi += 1
        while self._a_lo < self._a_hi and self._a_t[self._a_lo % cap] < instant - ATTACK_HALF_WINDOW_S - tol:
            i = self._a_lo % cap
            self._a_sum_rise -= self._a_rise[i]; self._a_sum_level -= self._a_level[i]
            self._a_lo += 1
        if self._a_hi == self._a_lo:
            return 1.0
        return max(0.0, self._a_sum_rise) / (max(0.0, self._a_sum_level) + 1e-6)

    def _no_beat(self, now: float, confidence: float, sig: Any) -> None:
        """Production's code, with the attack share added to the raw answer."""
        dt = 1.0 / 60.0 if self._nb_n == 0 else max(1e-4, now - self._nb_time[(self._nb_w - 1) % self._cap])
        if self._nb_start < 0.0:
            self._nb_start = now
        instant = now - self._nb_half
        if instant < self._nb_start:
            raw = 1.0
        else:
            count = self._k_count
            while self._nb_next < count and self._k_times[self._nb_next % KICK_QUEUE] <= instant:
                self._nb_next += 1
            gap = self._nb_half
            if self._nb_next < count:
                gap = self._k_times[self._nb_next % KICK_QUEUE] - instant
            if self._nb_next > 0:
                gap += instant - self._k_times[(self._nb_next - 1) % KICK_QUEUE]
            else:
                gap = 1e9
            raw = 0.0
            if gap > NO_BEAT_KICK_GAP_S:
                if confidence < NO_BEAT_UNSURE_BELOW or self._attack_share(instant, dt) < ATTACK_BELOW:
                    raw = 1.0

        w = self._nb_w
        if self._nb_n == self._cap:
            self._nb_votes -= self._nb_raw[self._nb_r]
            self._nb_r = (self._nb_r + 1) % self._cap
            self._nb_n -= 1
        self._nb_time[w] = now
        self._nb_raw[w] = raw
        self._nb_votes += raw
        self._nb_w = (w + 1) % self._cap
        self._nb_n += 1
        while self._nb_n > 1 and now - self._nb_time[self._nb_r] > self.lookahead_seconds:
            self._nb_votes -= self._nb_raw[self._nb_r]
            self._nb_r = (self._nb_r + 1) % self._cap
            self._nb_n -= 1
        if sig is not None and now - self._nb_start >= self.lookahead_seconds:
            sig.no_beat = bool(2.0 * self._nb_votes > self._nb_n)


class AttackNoBeatAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model; `no_beat` also says "no beat" where the low end has no drum attack."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._band_kick = AttackNoBeatSignals(self.nb_bands, self.lookahead_seconds)
