"""
research/experiments/models/KickLevelAudioAnalyzer.py - Candidate of the music lab: the `kick_level` slot.

Run research/scoreboard/runs/2026-12-02_kick_level_envelope (work list M06).

How loud the kick drum is, 0 to 1, from the three lowest bands of the front end (about 20 Hz to 100 Hz). Two parts,
both in dB, for each tick e of the delay line when the speakers reach it:

    L(e)    level of the three lowest bands, 10 log10(b0 + b1 + b2)
    excess  L(e) minus the lowest L within BED_S before and after e: how far the low end stands above its bed
            (a held bass note is the bed, a kick sticks out of it)
    env     a kick envelope: at a kick of the production finder, max(L(e), L(e+1)); then it falls ENV_FALL_DB_S a
            second, and never goes under ref - FLOOR_DB, where ref is the loudest kick heard, falling REF_FALL_DB_S a
            second when no louder kick comes
    value   clip((excess + WEIGHT * (env - (ref - FLOOR_DB))) / (SPAN_DB + WEIGHT * FLOOR_DB), 0, 1)

Speaker time: L is measured when the audio arrives and kept in a ring with its time; the value of an entry is computed
when it is LOOKAHEAD old, so the BED_S after it and the kicks confirmed after it (150 ms) are known. The kick times are
production's (private `_k_times`, `_k_count` of `self._band_kick`, read only; at promotion a proper hand-over). The slot
stays None until the first entry reaches the speakers.

Real-time (AXIOM-02): rings created in __init__ (lazily, on the first tick), scalar maths per tick.
"""
from __future__ import annotations

import math

import numpy as np

from music.BandKickSignals import KICK_QUEUE
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

BED_S: float = 0.25          # the bed is the lowest low level within this either side
ENV_FALL_DB_S: float = 200.0  # the kick envelope falls this fast after a hit
FLOOR_DB: float = 60.0       # ...never more than this under the loudest recent kick
REF_FALL_DB_S: float = 0.5   # the loudest-kick reference forgets this fast
WEIGHT: float = 0.5          # share of the envelope in the value
SPAN_DB: float = 30.0        # dB of excess that, with a full envelope, reads 1
N_LOW: int = 3


class KickLevelAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `kick_level` slot."""

    _kl_t = None

    def reset(self) -> None:
        super().reset()
        if self._kl_t is not None:
            self._kl_reset()

    def _kl_reset(self) -> None:
        self._kl_t.fill(0.0)
        self._kl_l.fill(0.0)
        self._kl_w = 0          # next write index
        self._kl_n = 0          # entries written so far (absolute count)
        self._kl_next = 0       # absolute index of the next entry to reach the speakers
        self._kl_kick = 0       # index of the first confirmed kick not yet matched to an entry
        self._kl_env = -1e9
        self._kl_ref = None
        self._kl_prev_t = None

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        if self._kl_t is None:
            cap = int(self.lookahead_seconds * 60 * 1.5) + 120
            self._kl_cap = cap
            self._kl_t = np.zeros(cap, dtype=np.float64)
            self._kl_l = np.zeros(cap, dtype=np.float64)
            self._kl_reset()

        bands = getattr(self.ingestion, "multiband_fft_values", None)
        if bands is None or len(bands) == 0:
            bands = self.ingestion.fft_band_values
        power = 0.0
        for b in range(min(N_LOW, len(bands))):
            power += float(bands[b])
        w = self._kl_w
        self._kl_t[w] = current_time
        self._kl_l[w] = 10.0 * math.log10(power + 1e-6)
        self._kl_w = (w + 1) % self._kl_cap
        self._kl_n += 1
        if self._kl_next < self._kl_n - self._kl_cap + 1:      # ticks faster than planned: skip the oldest
            self._kl_next = self._kl_n - self._kl_cap + 1

        sig = self.signals
        value = None
        # the entry closest to LOOKAHEAD old (not "at least": 300 ticks of the clock add up to a hair under 5 s)
        while self._kl_next < self._kl_n - 1 and \
                current_time - self._kl_t[self._kl_next % self._kl_cap] >= self.lookahead_seconds - 0.5 * dt:
            value = self._kl_entry(self._kl_next)
            self._kl_next += 1
        if value is not None and sig is not None:
            sig.kick_level = value

    def _kl_entry(self, a: int) -> float:
        """Value of the entry with absolute index a (time t), all its neighbours within BED_S being known."""
        cap, T, L = self._kl_cap, self._kl_t, self._kl_l
        i = a % cap
        t, lv = T[i], L[i]
        nxt = L[(a + 1) % cap]
        bed = lv
        j = a - 1
        while j >= max(0, self._kl_n - cap) and t - T[j % cap] <= BED_S:
            bed = min(bed, L[j % cap]); j -= 1
        j = a + 1
        while j < self._kl_n and T[j % cap] - t <= BED_S:
            bed = min(bed, L[j % cap]); j += 1
        excess = lv - bed

        step = 0.0 if self._kl_prev_t is None else max(0.0, t - self._kl_prev_t)
        self._kl_prev_t = t
        if self._kl_ref is not None:
            self._kl_ref -= REF_FALL_DB_S * step
        bk = self._band_kick
        times, count = bk._k_times, bk._k_count
        self._kl_kick = max(self._kl_kick, count - KICK_QUEUE)
        is_kick = False
        while self._kl_kick < count and times[self._kl_kick % KICK_QUEUE] <= t + 1e-6:
            if abs(times[self._kl_kick % KICK_QUEUE] - t) <= 1e-6:
                is_kick = True
            self._kl_kick += 1
        if is_kick:
            self._kl_env = max(lv, nxt)
            self._kl_ref = self._kl_env if self._kl_ref is None else max(self._kl_ref, self._kl_env)
        else:
            self._kl_env -= ENV_FALL_DB_S * step
        above = 0.0
        if self._kl_ref is not None:
            base = self._kl_ref - FLOOR_DB
            above = max(self._kl_env, base) - base
        return min(1.0, max(0.0, (excess + WEIGHT * above) / (SPAN_DB + WEIGHT * FLOOR_DB)))
