"""
music/SnareSignal.py - The truth-mirrored signal `snare`: a snare drum or a clap is hit on this tick.

Promoted from the music lab on 2026-12-25 with the owner's approval (research/scoreboard/runs/2026-12-25_snare_net/PROPOSAL.md).
Used by MultiBandOnsetAudioAnalyzer (the main analyzer) and by every model built on it, which call `update()` once per tick.

    snare   strength of the hit, 0..1, on one tick only; 0.0 otherwise; None until the first audio has reached the speakers

A small network with memory (weights: music/SnareNet.npz) reads the 32 bands of the front end, 60 times a second:

    x  = ln(1 + band) minus the level of the last 3 s        rise = x now minus x 3 ticks ago
    v  = tanh(A (x, rise) + a)     h = GRU(v, h)     score = c.h + d

It learned from what a drum tool says on 142 songs outside the 20 of the source of truth, and answers LATE ticks after the hit. A hit is
declared when the score is over THRESHOLD and stops rising, at least APART_S after the one before; its instant is LATE + 1 ticks ago.
Strength: level of the bands from 1.8 to 5 kHz against the loudest recent hit (mostly close to 1, it tells little).

- on nine check songs where two drum tools agree, it finds 92% of the snares and 88% of what it reports is one;
- with live sound (no look-ahead) each hit is known 5 ticks, 83 ms, after it is heard: music/LiveSnare.py then guesses the next ones;
- known mistakes: Plastic People from 280 to 300 s; toms and hand percussion can pass for a snare.

Real-time (AXIOM-02): fixed-size arrays created in __init__, filled in place.
"""
from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any

import numpy as np

from music.BandKickSignals import band_centres_hz

logger = logging.getLogger(__name__)

NET: Path = Path(__file__).with_name("SnareNet.npz")
THRESHOLD: float = 1.153     # a probability of 0.76
LATE: int = 4                # the network answers this many ticks after the hit
RISE_TICKS: int = 3
APART_S: float = 0.1         # two snares are at least this far apart
LEVEL_KEEP: float = math.exp(-1.0 / 180.0)      # 3 s at 60 ticks a second
CRACK_HZ = (1800.0, 5000.0)
LOUD_FALL_S: float = 8.0     # the loudest recent hit is forgotten at this speed
QUEUE: int = 128             # hits waiting for the speakers


class SnareSignal:
    """Listens on every tick; writes `snare` when the speakers reach a hit, at once when there is no look-ahead."""

    def __init__(self, nb_bands: int, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        self.available: bool = NET.exists()
        if self.available:
            with np.load(NET) as d:
                w = {k: d[k].astype(np.float64) for k in d.files}
            self.available = len(w["mean"]) == 2 * nb_bands
        if not self.available:
            logger.warning("the snare weights (%s) are missing or do not fit %d bands: `snare` stays empty", NET.name, nb_bands)
            return
        self._mean, self._scale = w["mean"], 1.0 / w["scale"]
        self._in_w, self._in_b = w["in_w"], w["in_b"]
        self._u_w, self._h_w = w["u_w"], w["h_w"]
        self._u_b = w["u_b"]
        self._h_b = w["h_b"]
        self._out, self._out_b = w["out"], float(w["out_b"][0])
        n, bands = len(self._out), len(self._mean) // 2
        self._n, self._bands = n, bands
        self._past = np.zeros((RISE_TICKS, bands))
        self._x, self._v, self._h = np.zeros(2 * bands), np.zeros(n), np.zeros(n)
        self._u3, self._h3, self._new = np.zeros(3 * n), np.zeros(3 * n), np.zeros(n)
        centres = band_centres_hz(bands)
        self._lo, self._hi = (int(i) for i in np.searchsorted(centres, CRACK_HZ))
        self._crack = np.zeros(LATE + 4)
        self._q_t, self._q_s = np.zeros(QUEUE), np.zeros(QUEUE)
        self.reset()

    @property
    def memory(self) -> np.ndarray:
        """The memory cells of the network after this tick; music/HatSignal.py reads the hi-hat from them. Not to be written."""
        return self._h

    def reset(self) -> None:
        if not self.available:
            return
        for a in (self._past, self._h, self._crack, self._q_t, self._q_s):
            a.fill(0.0)
        self._ticks, self._level, self._loud = 0, 0.0, 0.0
        self.score = self._before = -20.0
        self._last = -1e9
        self._start = -1.0
        self._w = self._r = 0

    def _step(self, bands: Any) -> None:
        b, x, n = self._bands, self._x, self._n
        level = math.log1p(float(np.mean(bands)))
        if not math.isfinite(level):                                # a broken block of audio must not stay in the memory
            return
        self._level = level if self._ticks == 0 else LEVEL_KEEP * self._level + (1.0 - LEVEL_KEEP) * level
        now, rise = x[:b], x[b:]
        np.log1p(bands, out=now)
        now -= self._level
        if self._ticks == 0:
            self._past[:] = now
        row = self._past[self._ticks % RISE_TICKS]
        np.subtract(now, row, out=rise)
        row[:] = now
        x -= self._mean
        x *= self._scale
        np.dot(self._in_w, x, out=self._v)
        self._v += self._in_b
        np.tanh(self._v, out=self._v)
        np.dot(self._u_w, self._v, out=self._u3)
        self._u3 += self._u_b
        np.dot(self._h_w, self._h, out=self._h3)
        self._h3 += self._h_b
        u3, h3, new = self._u3, self._h3, self._new
        gates = u3[:2 * n]
        gates += h3[:2 * n]
        np.negative(gates, out=gates)
        np.exp(gates, out=gates)
        gates += 1.0
        np.reciprocal(gates, out=gates)
        r, z = u3[:n], u3[n:2 * n]
        np.multiply(r, h3[2 * n:], out=new)
        new += u3[2 * n:]
        np.tanh(new, out=new)
        self._h -= new                       # h = z h + (1 - z) new = new + z (h - new)
        self._h *= z
        self._h += new
        self._before, self.score = self.score, float(np.dot(self._out, self._h)) + self._out_b

    def update_from(self, analyzer: Any, now: float, dt: float) -> None:
        """One tick, reading the bands of a MultiBandOnsetAudioAnalyzer (or a model built on it)."""
        self.update(now, dt, analyzer.ingestion.multiband_fft_values, analyzer.signals)

    def update(self, now: float, dt: float, bands: Any, signals: Any) -> None:
        if not self.available:
            return
        self._step(bands)
        crack = float(np.mean(bands[self._lo:self._hi]))
        self._crack[self._ticks % len(self._crack)] = crack if math.isfinite(crack) else 0.0
        if self._ticks == 0:
            self._start = now
        self._ticks += 1
        self._loud *= math.exp(-dt / LOUD_FALL_S)
        if self._before > THRESHOLD and self.score <= self._before and now - self._last > APART_S:
            self._last = now
            crack = float(self._crack.max())
            self._loud = max(self._loud, crack, 1e-9)
            i = self._w % QUEUE
            self._q_t[i], self._q_s[i] = now - (LATE + 1) * dt, min(1.0, max(0.05, crack / self._loud))
            self._w += 1
        s = now - self.lookahead_seconds
        if signals is None or s < self._start:
            return
        signals.snare = 0.0
        while self._r < self._w and self._q_t[self._r % QUEUE] <= s + 0.5 * dt:
            signals.snare = float(self._q_s[self._r % QUEUE])
            self._r += 1
