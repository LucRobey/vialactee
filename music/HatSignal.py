"""
music/HatSignal.py - The truth-mirrored signal `hat`: a hi-hat is hit on this tick.

Promoted from the music lab on 2026-12-27 with the owner's approval (research/scoreboard/runs/2026-12-27_hat_net/PROPOSAL.md).
Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by every model built on it, which call `update()` once per tick, after the snare.

    hat   strength of the hit, 0..1, on one tick only; 0.0 otherwise; None until the first audio has reached the speakers

The network of music/SnareSignal.py learned five drums at once. Its 48 memory cells h also hold an answer for the hi-hat, read here
(weights c and d: music/HatNet.npz):

    score = c.h + d

A hit is declared when the score is over THRESHOLD and stops rising, at least APART_S after the one before; its instant is LATE + 1 ticks
ago. Strength: level of the bands from 8 to 16 kHz against the loudest recent hit.

- on nine check songs where two drum tools agree, it finds 89% of the hi-hats and 85% of what it reports is one;
- with live sound (no look-ahead) each hit is written 5 ticks, 83 ms, after it is heard;
- known mistakes: a ride or a crash can pass for a hi-hat (on 38% of those of Sweet Child O' Mine).

Real-time (AXIOM-02): fixed-size arrays created in __init__, filled in place.
"""
from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any

import numpy as np

from music.BandKickSignals import band_centres_hz
from music.SnareSignal import LATE, LOUD_FALL_S, QUEUE, SnareSignal

logger = logging.getLogger(__name__)

NET: Path = Path(__file__).with_name("HatNet.npz")
THRESHOLD: float = math.log(0.70 / 0.30)     # a probability of 0.70
APART_S: float = 0.07                        # two hi-hats are at least this far apart: sixteenths up to 210 BPM
SIZZLE_HZ = (8000.0, 16000.0)


class HatSignal:
    """Reads the memory of the snare network on every tick; writes `hat` when the speakers reach a hit, at once when there is no look-ahead."""

    def __init__(self, snare: SnareSignal, nb_bands: int, lookahead_seconds: float) -> None:
        self._snare = snare
        self.lookahead_seconds: float = float(lookahead_seconds)
        self.available: bool = snare.available and NET.exists()
        if self.available:
            with np.load(NET) as d:
                self._out, self._out_b = d["out"].astype(np.float64), float(d["out_b"][0])
            self.available = len(self._out) == len(snare.memory)
        if not self.available:
            logger.warning("the hi-hat weights (%s) are missing or do not fit the snare network: `hat` stays empty", NET.name)
            return
        self._lo, self._hi = (int(i) for i in np.searchsorted(band_centres_hz(nb_bands), SIZZLE_HZ))
        self._sizzle = np.zeros(LATE + 4)
        self._q_t, self._q_s = np.zeros(QUEUE), np.zeros(QUEUE)
        self.reset()

    def reset(self) -> None:
        if not self.available:
            return
        for a in (self._sizzle, self._q_t, self._q_s):
            a.fill(0.0)
        self._ticks, self._loud = 0, 0.0
        self.score = self._before = -20.0
        self._last, self._start = -1e9, -1.0
        self._w = self._r = 0

    def update(self, now: float, dt: float, bands: Any, signals: Any) -> None:
        if not self.available:
            return
        self._before, self.score = self.score, float(np.dot(self._out, self._snare.memory)) + self._out_b
        level = float(np.mean(bands[self._lo:self._hi]))
        self._sizzle[self._ticks % len(self._sizzle)] = level if math.isfinite(level) else 0.0
        if self._ticks == 0:
            self._start = now
        self._ticks += 1
        self._loud *= math.exp(-dt / LOUD_FALL_S)
        if self._before > THRESHOLD and self.score <= self._before and now - self._last > APART_S:
            self._last = now
            level = float(self._sizzle.max())
            self._loud = max(self._loud, level, 1e-9)
            i = self._w % QUEUE
            self._q_t[i], self._q_s[i] = now - (LATE + 1) * dt, min(1.0, max(0.05, level / self._loud))
            self._w += 1
        s = now - self.lookahead_seconds
        if signals is None or s < self._start:
            return
        signals.hat = 0.0
        while self._r < self._w and self._q_t[self._r % QUEUE] <= s + 0.5 * dt:
            signals.hat = float(self._q_s[self._r % QUEUE])
            self._r += 1
