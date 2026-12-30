"""
music/SectionChangeSignal.py - The truth-mirrored signal `section_change`: the song has just moved to a new part.

Promoted from the music lab on 2026-12-30 with the owner's approval (research/scoreboard/runs/2026-12-29_new_part/PROPOSAL.md).
Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by every model built on it, which call `update()` once per tick, after the
eleven levels of LEVELS. It has nothing to do with `Listener.is_verse_chorus_change`, which the panel transitions read.

    section_change   True on one tick, else False, None until the first audio has reached the speakers

How: x is the list of the eleven levels, averaged over blocks of BLOCK_S,

    d = | mean of x over the last 1.6 s - mean of x over the 7 s before them |          root of the summed squares
    u = running mean of d over USUAL_S, never under USUAL_FLOOR                          how much this song usually moves
    new part when d / u goes over LIMIT, at least GAP_S after the last one, once d / u has come back under LIMIT / 2

- the owner heard 21 of its marks without knowing the rule: 20 are new parts. They come about 1.5 s after the part starts;
- it only looks back, so it works the same with live sound. A part that keeps the same instruments at the same level is not heard.

Real-time (AXIOM-02): fixed-size arrays created in __init__, filled in place.
"""
from __future__ import annotations

from typing import Any, Tuple

import numpy as np

LEVELS: Tuple[str, ...] = ("drums_level", "bass_level", "vocal_level", "other_level", "loudness", "band_sub", "band_bass", "band_mid",
                           "band_high", "brightness", "fullness")
BLOCK_S: float = 0.1
SHORT: int = 16                     # blocks of "now"
LONG: int = 70                      # blocks of "before"
LEAST: int = 40                     # blocks of "before" needed to answer
USUAL_S: float = 30.0
USUAL_FLOOR: float = 0.05
WARM: int = 30                      # distances needed before the usual one means something
LIMIT: float = 2.1
GAP_S: float = 10.0


class SectionChangeSignal:
    def __init__(self) -> None:
        n = len(LEVELS)
        self._ring = np.zeros((SHORT + LONG, n))
        self._block, self._now, self._before = np.zeros(n), np.zeros(n), np.zeros(n)
        self.reset()

    def reset(self) -> None:
        for a in (self._ring, self._block, self._now, self._before):
            a.fill(0.0)
        self._filled = 0.0                                            # seconds in the block being filled
        self._ticks = self._count = self._seen = 0                    # ticks in it, blocks complete, distances measured
        self._usual, self._since, self._armed = 0.0, GAP_S, True
        self.score = 0.0

    def update(self, dt: float, signals: Any) -> None:
        if signals.loudness is None:                                  # the music has not reached the speakers yet
            signals.section_change = None
            return
        signals.section_change = False
        for i, name in enumerate(LEVELS):
            v = getattr(signals, name)
            if v is not None:
                self._block[i] += v
        self._ticks += 1
        self._filled += dt
        self._since += dt
        if self._filled < BLOCK_S - 1e-6:
            return
        self._filled = max(0.0, self._filled - BLOCK_S) if self._filled < 2 * BLOCK_S else 0.0
        self._block /= self._ticks
        signals.section_change = self._push()
        self._block.fill(0.0)
        self._ticks = 0

    def _push(self) -> bool:
        """One block is complete: move the two windows by one block and answer."""
        size, c = SHORT + LONG, self._count
        self._now += self._block
        if c >= SHORT:                                                # the block that leaves "now" enters "before"
            gone = self._ring[(c - SHORT) % size]
            self._now -= gone
            self._before += gone
        if c >= size:
            self._before -= self._ring[c % size]
        self._ring[c % size] = self._block
        self._count = c + 1
        before = min(LONG, self._count - SHORT)
        if before < LEAST:
            return False
        d2 = 0.0
        for i in range(len(LEVELS)):
            e = self._now[i] / SHORT - self._before[i] / before
            d2 += e * e
        d = d2 ** 0.5
        self._seen += 1
        self._usual += max(BLOCK_S / USUAL_S, 1.0 / self._seen) * (d - self._usual)
        self.score = d / max(self._usual, USUAL_FLOOR) if self._seen > WARM else 0.0
        if self.score < 0.5 * LIMIT:
            self._armed = True
        if self.score > LIMIT and self._armed and self._since >= GAP_S:
            self._since, self._armed = 0.0, False
            return True
        return False
