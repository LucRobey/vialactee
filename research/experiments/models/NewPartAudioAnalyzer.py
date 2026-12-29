"""
research/experiments/models/NewPartAudioAnalyzer.py - Candidate of the music lab: does the song move to a new part?

Run research/scoreboard/runs/2026-12-29_new_part (work list M54). Fills `section_change` from the eleven levels the main analyzer
already gives, at speaker time and looking only backwards (nothing depends on the look-ahead).

    x(t)  the eleven levels, averaged over blocks of 0.1 s
    d(t)  = | mean of x over the last 1.6 s  -  mean of x over the 7 s before them |        (root of the summed squares)
    u(t)  = running mean of d over about 30 s: how much this song usually moves (never under 0.05)
    new part  when d / u goes over 2.1, at least 10 s after the last one, and only once d / u has come back under 1.05
"""
from __future__ import annotations

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

LEVELS = ("drums_level", "bass_level", "vocal_level", "other_level", "loudness", "band_sub", "band_bass", "band_mid", "band_high",
          "brightness", "fullness")
BLOCK_S = 0.1
SHORT = 16                  # blocks of "now"
LONG = 70                   # blocks of "before"
LEAST = 40                  # blocks of "before" needed to answer
USUAL_S = 30.0
USUAL_FLOOR = 0.05
WARM = 30                   # distances needed before the usual one means something
LIMIT = 2.1
GAP_S = 10.0


class NewPartAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus its own `section_change`."""

    claimed_slots = ("section_change",)

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        n = len(LEVELS)
        self._np_ring = np.zeros((SHORT + LONG, n))
        self._np_block, self._np_now, self._np_before = np.zeros(n), np.zeros(n), np.zeros(n)
        self._np_clear()

    def _np_clear(self) -> None:
        self._np_ring.fill(0.0); self._np_block.fill(0.0); self._np_now.fill(0.0); self._np_before.fill(0.0)
        self._np_time = self._np_filled = 0.0
        self._np_ticks = self._np_count = self._np_seen = 0
        self._np_usual, self._np_since, self._np_armed = 0.0, GAP_S, True
        self.new_part_score = 0.0

    def reset(self, *args, **kwargs) -> None:
        super().reset(*args, **kwargs)
        self._np_clear()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        s = self.signals
        if s.loudness is None:                      # the music has not reached the speakers yet
            s.section_change = None
            return
        s.section_change = False
        for i, name in enumerate(LEVELS):
            v = getattr(s, name)
            if v is not None:
                self._np_block[i] += v
        self._np_ticks += 1
        self._np_filled += dt
        self._np_since += dt
        if self._np_filled < BLOCK_S - 1e-6:
            return
        self._np_filled = max(0.0, self._np_filled - BLOCK_S) if self._np_filled < 2 * BLOCK_S else 0.0
        self._np_block /= self._np_ticks
        s.section_change = self._np_push()
        self._np_block.fill(0.0)
        self._np_ticks = 0

    def _np_push(self) -> bool:
        """One block of 0.1 s is complete: move the two windows by one block and answer."""
        size, c = SHORT + LONG, self._np_count
        self._np_now += self._np_block
        if c >= SHORT:                              # the block that leaves "now" enters "before"
            gone = self._np_ring[(c - SHORT) % size]
            self._np_now -= gone
            self._np_before += gone
        if c >= size:
            self._np_before -= self._np_ring[c % size]
        self._np_ring[c % size] = self._np_block
        self._np_count = c + 1
        before = min(LONG, self._np_count - SHORT)
        if before < LEAST:
            return False
        d2 = 0.0
        for i in range(len(LEVELS)):
            e = self._np_now[i] / SHORT - self._np_before[i] / before
            d2 += e * e
        d = d2 ** 0.5
        self._np_seen += 1
        self._np_usual += max(BLOCK_S / USUAL_S, 1.0 / self._np_seen) * (d - self._np_usual)
        self.new_part_score = d / max(self._np_usual, USUAL_FLOOR) if self._np_seen > WARM else 0.0
        if self.new_part_score < 0.5 * LIMIT:
            self._np_armed = True
        if self.new_part_score > LIMIT and self._np_armed and self._np_since >= GAP_S:
            self._np_since, self._np_armed = 0.0, False
            return True
        return False
