"""
research/experiments/models/BeatStrengthAudioAnalyzer.py - Candidate of the music lab: the `beat_strength` slot.

Run research/scoreboard/runs/2026-12-04_beat_strength (work list M07).

How hard the drums hit around now, 0 to 1; read at a beat, it is how hard the drums mark that beat. From the rise of
the four lowest bands of the front end (mel bands centred at about 100, 180, 280 and 380 Hz, together covering
20 Hz to 500 Hz: the kick and the body of the snare, but also the bass):

    x(k)    10 log10(dE_0 + dE_1 + dE_2 + dE_3 + 1e-6): the low onset of tick k in dB, where dE_b is the rise of band
            b this tick (production's `self.dE`, max(0, E_b(k) - E_b(k-1)))
    h(k)    the largest x over the last HOLD_S: a level with the gaps between hits filled in
    ref     the REF_Q-th percentile of every h heard so far (a histogram of 0.5 dB bins, each count fading with a time
            constant of FORGET_S): the level of the song's loud hits. It is read when the entry reaches the speakers,
            so it already holds the look-ahead's 5 s of future.
    m(e)    the largest x within WIN ticks before and after the entry e reaching the speakers (the truth looks 60 ms
            either side of the beat)
    value   clip((m(e) - ref - FLOOR_DB) / (FULL_DB - FLOOR_DB), 0, 1): FLOOR_DB under the reference reads 0,
            FULL_DB under it reads 1.

Not held from beat to beat: holding the value of our own beats cost 4 to 17 points in the lab (our beats sit about
20 ms early and are sometimes at the wrong tempo). The slot stays None until the first entry reaches the speakers.

Real-time (AXIOM-02): rings and the histogram created on the first tick, updated in place; scalar maths per tick.
"""
from __future__ import annotations

import math

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

N_LOW: int = 4              # the four lowest bands
HOLD_S: float = 0.5         # h: the largest x over this long, for the reference
REF_Q: float = 95.0         # the reference is this percentile of the heard h...
FORGET_S: float = 60.0      # ...each count fading with this time constant
WIN: int = 4                # m: the largest x within this many ticks (60 a second: 67 ms) either side
FLOOR_DB: float = -20.0     # this far under the reference reads 0
FULL_DB: float = -3.0       # this far under the reference reads 1
LO_DB, BIN_DB, N_BINS = -60.0, 0.5, 200     # histogram: 0.5 dB bins from -60 dB to +40 dB


class BeatStrengthAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `beat_strength` slot."""

    _bs_t = None

    def reset(self) -> None:
        super().reset()
        if self._bs_t is not None:
            self._bs_reset()

    def _bs_reset(self) -> None:
        self._bs_t.fill(0.0)
        self._bs_x.fill(LO_DB)
        self._bs_hist.fill(0.0)
        self._bs_w = 0          # next write index
        self._bs_n = 0          # entries written so far (absolute count)
        self._bs_next = 0       # absolute index of the next entry to reach the speakers
        self._bs_prev = None    # arrival time of the previous tick

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        if self._bs_t is None:
            cap = int(self.lookahead_seconds * 60 * 1.5) + 120
            self._bs_cap = cap
            self._bs_t = np.zeros(cap, dtype=np.float64)
            self._bs_x = np.zeros(cap, dtype=np.float64)
            self._bs_hist = np.zeros(N_BINS, dtype=np.float64)
            self._bs_cum = np.zeros(N_BINS, dtype=np.float64)
            self._bs_reset()

        # --- arrival: the low onset in dB, and its held level into the histogram
        flux = 0.0
        dE = self.dE
        for b in range(min(N_LOW, len(dE))):
            flux += float(dE[b])
        x = 10.0 * math.log10(flux + 1e-6)
        cap, w = self._bs_cap, self._bs_w
        self._bs_t[w] = current_time
        self._bs_x[w] = x
        self._bs_w = (w + 1) % cap
        self._bs_n += 1
        held = x
        j = self._bs_n - 2
        while j >= max(0, self._bs_n - cap) and current_time - self._bs_t[j % cap] < HOLD_S:
            held = max(held, self._bs_x[j % cap])
            j -= 1
        step = dt if self._bs_prev is None else max(0.0, current_time - self._bs_prev)
        self._bs_prev = current_time
        if step > 0.0:
            self._bs_hist *= math.exp(-step / FORGET_S)
        k = int((held - LO_DB) / BIN_DB)
        self._bs_hist[min(N_BINS - 1, max(0, k))] += 1.0
        if self._bs_next < self._bs_n - cap + WIN + 1:      # ticks faster than planned: skip the oldest
            self._bs_next = self._bs_n - cap + WIN + 1

        # --- speaker time: the entries closest to LOOKAHEAD old, once the WIN entries after them are known
        value = None
        while self._bs_next < self._bs_n - WIN and \
                current_time - self._bs_t[self._bs_next % cap] >= self.lookahead_seconds - 0.5 * dt:
            value = self._bs_value(self._bs_next)
            self._bs_next += 1
        if value is not None and self.signals is not None:
            self.signals.beat_strength = value

    def _bs_value(self, a: int) -> float:
        cap, X = self._bs_cap, self._bs_x
        m = X[a % cap]
        for j in range(max(0, a - WIN, self._bs_n - cap), a + WIN + 1):
            m = max(m, X[j % cap])
        np.cumsum(self._bs_hist, out=self._bs_cum)
        total = self._bs_cum[N_BINS - 1]
        if total <= 0.0:
            return 0.0
        i = int(np.searchsorted(self._bs_cum, REF_Q / 100.0 * total))
        ref = LO_DB + BIN_DB * (i + 0.5)
        return min(1.0, max(0.0, (m - ref - FLOOR_DB) / (FULL_DB - FLOOR_DB)))
