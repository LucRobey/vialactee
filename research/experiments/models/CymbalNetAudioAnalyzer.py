"""
research/experiments/models/CymbalNetAudioAnalyzer.py - Candidate of the music lab: when is a crash or a ride hit?

Run research/scoreboard/runs/2026-12-28_cymbal_net (work list M47). A second small network, of the same shape as the one of
music/SnareSignal.py (32 bands, each minus the level of the last 3 s, and their rise over 3 ticks), learned with more weight on cymbals:

    v = tanh(A x + a)     h = GRU(v, h)     score = c.h + d

A hit is declared when the score is over THRESHOLD and stops rising, at least APART_S after the one before; its instant is LATE + 1 ticks
ago. Strength: level of the bands from 5 to 16 kHz against the loudest recent hit. Fixed-size arrays only (AXIOM-02).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from music.BandKickSignals import band_centres_hz
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.SnareSignal import LEVEL_KEEP, LOUD_FALL_S, QUEUE, RISE_TICKS

WEIGHTS: Path = Path(__file__).resolve().parents[2] / "scoreboard" / "runs" / "2026-12-28_cymbal_net" / "cymbal.npz"
APART_S: float = 0.1
METAL_HZ = (5000.0, 16000.0)


class Cymbal:
    def __init__(self, nb_bands: int, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        with np.load(WEIGHTS) as d:
            w = {k: d[k].astype(np.float64) for k in d.files}
        self._mean, self._scale = w["mean"], 1.0 / w["scale"]
        self._in_w, self._in_b, self._u_w, self._u_b, self._h_w, self._h_b = (w[k] for k in ("in_w", "in_b", "u_w", "u_b", "h_w", "h_b"))
        self._out, self._out_b, self.late, self.threshold = w["out"], float(w["out_b"][0]), int(w["late"][0]), float(w["threshold"][0])
        n = self._n = len(self._out)
        self._past = np.zeros((RISE_TICKS, nb_bands))
        self._x, self._v, self._h, self._new = np.zeros(2 * nb_bands), np.zeros(n), np.zeros(n), np.zeros(n)
        self._u3, self._h3 = np.zeros(3 * n), np.zeros(3 * n)
        self._lo, self._hi = (int(i) for i in np.searchsorted(band_centres_hz(nb_bands), METAL_HZ))
        self._metal = np.zeros(self.late + 4)
        self._q_t, self._q_s = np.zeros(QUEUE), np.zeros(QUEUE)
        self.reset()

    def reset(self) -> None:
        for a in (self._past, self._h, self._metal, self._q_t, self._q_s):
            a.fill(0.0)
        self._ticks, self._level, self._loud = 0, 0.0, 0.0
        self.score = self._before = -20.0
        self._last, self._start = -1e9, -1.0
        self._w = self._r = 0

    def _step(self, bands: Any) -> None:
        level = math.log1p(float(np.mean(bands)))
        if not math.isfinite(level):                                # a broken block of audio must not stay in the memory
            return
        n, b, x = self._n, len(self._x) // 2, self._x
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
        gates, new = self._u3[:2 * n], self._new
        gates += self._h3[:2 * n]
        np.negative(gates, out=gates)
        np.exp(gates, out=gates)
        gates += 1.0
        np.reciprocal(gates, out=gates)
        np.multiply(gates[:n], self._h3[2 * n:], out=new)
        new += self._u3[2 * n:]
        np.tanh(new, out=new)
        self._h -= new                                              # h = new + z (h - new)
        self._h *= gates[n:]
        self._h += new
        self._before, self.score = self.score, float(np.dot(self._out, self._h)) + self._out_b

    def update(self, now: float, dt: float, bands: Any, signals: Any) -> None:
        self._step(bands)
        level = float(np.mean(bands[self._lo:self._hi]))
        self._metal[self._ticks % len(self._metal)] = level if math.isfinite(level) else 0.0
        if self._ticks == 0:
            self._start = now
        self._ticks += 1
        self._loud *= math.exp(-dt / LOUD_FALL_S)
        if self._before > self.threshold and self.score <= self._before and now - self._last > APART_S:
            self._last = now
            level = float(self._metal.max())
            self._loud = max(self._loud, level, 1e-9)
            i = self._w % QUEUE
            self._q_t[i], self._q_s[i] = now - (self.late + 1) * dt, min(1.0, max(0.05, level / self._loud))
            self._w += 1
        s = now - self.lookahead_seconds
        if signals is None or s < self._start:
            return
        signals.cymbal = 0.0
        while self._r < self._w and self._q_t[self._r % QUEUE] <= s + 0.5 * dt:
            signals.cymbal = float(self._q_s[self._r % QUEUE])
            self._r += 1


class CymbalNetAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus `cymbal`."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._cymbal = Cymbal(self.nb_bands, self.lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_cymbal"):                         # the parent may call it while it is being built
            self._cymbal.reset()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._cymbal.update(current_time, dt, self.ingestion.multiband_fft_values, self.signals)
