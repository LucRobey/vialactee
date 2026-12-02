"""
research/experiments/models/KickPresentHold2AudioAnalyzer.py - Candidate of the music lab: `kick_present` held only
where the kicks are dense somewhere.

Run research/scoreboard/runs/2026-12-01_kick_present_hold_new_kicks (work list M13, third pass): the rule of run 2026-12-01_kick_present_hold, re-tuned on the kicks of the promoted decay test and the corrected truth of Message In A Bottle.

Production says the kick is present when a kick falls within 2 s before the instant and within 2 s after it (the
"loose" rule). A few false kicks are enough to make such stretches where there is no kick drum. This candidate keeps
a loose stretch only once a dense moment has been found in it: an instant u, inside the stretch, with at least
HOLD_NEED kicks in (u - HOLD_WINDOW_S, u] and at least HOLD_NEED in (u, u + HOLD_WINDOW_S]. The stretch is switched
on HOLD_LEAD_S before its first dense moment and kept on to its end, so the end of a passage is production's.

Live: the speakers play instant s = now - L (L = 5 s look-ahead). A probe walks HOLD_LEAD_S ahead of s, at
u = s + HOLD_LEAD_S, and needs the kicks up to u + HOLD_WINDOW_S = s + 5 s: just heard. The probe notes when
each loose stretch starts and when it first becomes dense (a small ring of the last stretches). At s, the slot is
production's loose answer AND "the stretch that holds s has had its dense moment by s + HOLD_LEAD_S".

Same kicks as production: the kick times found by music/BandKickSignals.py at arrival time (private fields
`_k_times`, `_k_count` of `self._band_kick`, read only; at promotion this becomes a proper hand-over).
The slot stays None while production's own `kick_present` is None.

Real-time (AXIOM-02): integer pointers that only move forward and a ring of 8 stretches, created once.
"""
from __future__ import annotations

import numpy as np

from music.BandKickSignals import KICK_GAP_S, KICK_QUEUE
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

HOLD_WINDOW_S: float = 4.0   # the dense moment looks this far before and after
HOLD_NEED: int = 4           # kicks needed on each side (1 a second)
HOLD_LEAD_S: float = 1.0     # the stretch switches on this long before its first dense moment
RING: int = 8                # stretches remembered by the probe


class KickPresentHold2AudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer; a `kick_present` stretch counts only once its kicks are dense somewhere."""

    _hp_lo = _hp_mid = _hp_hi = 0           # probe pointers: first kick after u - W, after u, after u + W
    _hp_on = False                          # loose answer at the probe on the previous tick
    _hp_n = 0                               # stretches started so far
    _hp_ring_start = None                   # start time of the last RING stretches
    _hp_ring_dense = None                   # time of their first dense moment, +inf while none

    def reset(self) -> None:
        super().reset()
        self._hp_lo = self._hp_mid = self._hp_hi = 0
        self._hp_on = False
        self._hp_n = 0
        if self._hp_ring_start is not None:
            self._hp_ring_start.fill(0.0)
            self._hp_ring_dense.fill(np.inf)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        if self._hp_ring_start is None:
            self._hp_ring_start = np.zeros(RING, dtype=np.float64)
            self._hp_ring_dense = np.full(RING, np.inf, dtype=np.float64)
        self._probe(current_time - self.lookahead_seconds + HOLD_LEAD_S)

        sig = self.signals
        if sig is None or sig.kick_present is None:
            return
        if not sig.kick_present or self._hp_n == 0:
            sig.kick_present = False if self._hp_n == 0 else sig.kick_present
            return
        s = current_time - self.lookahead_seconds
        # the latest stretch the probe saw start at or before s is the one that holds s
        k = self._hp_n - 1
        while k > self._hp_n - RING and k > 0 and self._hp_ring_start[k % RING] > s:
            k -= 1
        sig.kick_present = bool(self._hp_ring_start[k % RING] <= s and
                                self._hp_ring_dense[k % RING] <= s + HOLD_LEAD_S)

    def _probe(self, u: float) -> None:
        """Advance the probe to instant u: loose answer at u, dense answer at u, and the stretch record."""
        bk = self._band_kick
        times, count = bk._k_times, bk._k_count
        if count < self._hp_hi:                         # the kick finder was reset under us
            self._hp_lo = self._hp_mid = self._hp_hi = 0
        oldest = count - KICK_QUEUE
        self._hp_lo = max(self._hp_lo, oldest)
        self._hp_mid = max(self._hp_mid, self._hp_lo)
        self._hp_hi = max(self._hp_hi, self._hp_mid)
        while self._hp_lo < count and times[self._hp_lo % KICK_QUEUE] <= u - HOLD_WINDOW_S:
            self._hp_lo += 1
        while self._hp_mid < count and times[self._hp_mid % KICK_QUEUE] <= u:
            self._hp_mid += 1
        while self._hp_hi < count and times[self._hp_hi % KICK_QUEUE] <= u + HOLD_WINDOW_S:
            self._hp_hi += 1

        mid = self._hp_mid
        loose = (mid > 0 and mid - 1 >= oldest and u - times[(mid - 1) % KICK_QUEUE] <= KICK_GAP_S and
                 mid < count and times[mid % KICK_QUEUE] - u <= KICK_GAP_S)
        if loose and not self._hp_on:                   # a new stretch starts at the probe
            slot = self._hp_n % RING
            self._hp_ring_start[slot] = u
            self._hp_ring_dense[slot] = np.inf
            self._hp_n += 1
        self._hp_on = loose
        if loose:
            slot = (self._hp_n - 1) % RING
            if self._hp_ring_dense[slot] == np.inf and \
                    self._hp_mid - self._hp_lo >= HOLD_NEED and self._hp_hi - self._hp_mid >= HOLD_NEED:
                self._hp_ring_dense[slot] = u


