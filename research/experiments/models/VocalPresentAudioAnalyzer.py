"""Candidate of run 2026-12-22_vocal_present_net (work list M39): is someone singing, yes or no.

A small network with memory looks at the 32 bands 20 times a second. B_b is the front end's value of band b, averaged over 0.05 s where shown <.>.

    x_b = <ln(B_b + 1)> - m,    m = 3 s average of ln(mean over b of <B_b> + 1)          the shape of the sound; its volume does not matter
    u   = tanh(W x + w)                                                                  48 values, x first put on a common scale
    z, r = sigmoid(Z u + Z' h + z0), sigmoid(R u + R' h + r0)                            what to keep, what to forget
    h   = z h + (1 - z) tanh(N u + n0 + r (N' h + n1))                                   48 values of memory (a gated recurrent unit)
    p   = v . h + v0                                                                     0 = as likely as not
    vocal_present turns on when p > ON and off when p < OFF                              ON is high: a false voice costs twice a missed one

The weights (VocalPresentNet.npz) are learned from the 49 songs of the music folder outside the truth, the ten open songs, and the backing tracks
of all of them, in which nobody sings (runs/2026-12-22_vocal_present_net/fit_final.py). Nothing uses the future; with a look-ahead the answer is
released early by LAG_S, its own lateness.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

STEP_S: float = 0.05
LEVEL_KEEP: float = math.exp(-STEP_S / 3.0)
ON, OFF = 1.5, 0.0
LAG_S: float = 0.35
NET = Path(__file__).with_name("VocalPresentNet.npz")


class VocalPresent:
    NET, ON, OFF = NET, ON, OFF

    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        with np.load(self.NET) as d:
            self._net = {k: d[k].astype(np.float64) for k in d.files}
        self._wait: float = max(0.0, lookahead_seconds - LAG_S)
        n, h = len(self._net["mean"]), len(self._net["out"])
        self._log, self._sum_log, self._sum, self._h = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(h)
        self._cap: int = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time, self._value = np.zeros(self._cap), np.zeros(self._cap, dtype=bool)
        self.reset()

    def reset(self) -> None:
        for a in (self._sum_log, self._sum, self._h):
            a.fill(0.0)
        self._ticks = self._write = self._read = self._count = 0
        self._age, self._level = 0.0, -1.0
        self.score: float = -10.0
        self.on: bool = False

    def _step(self) -> None:
        net, h = self._net, self._h
        level = math.log(float(self._sum.mean()) / self._ticks + 1.0)
        self._level = level if self._level < 0.0 else LEVEL_KEEP * self._level + (1.0 - LEVEL_KEEP) * level
        x = (self._sum_log / self._ticks - self._level - net["mean"]) / net["scale"]
        u = np.tanh(net["in_w"] @ x + net["in_b"])
        a, b = (net["u_w"] @ u + net["u_b"]).reshape(3, -1), (net["h_w"] @ h + net["h_b"]).reshape(3, -1)
        gates = 1.0 / (1.0 + np.exp(-np.clip(a[:2] + b[:2], -50.0, 50.0)))
        h[:] = gates[1] * h + (1.0 - gates[1]) * np.tanh(a[2] + gates[0] * b[2])
        self.score = float(net["out"] @ h + net["out_b"][0])
        self.on = self.score > (self.OFF if self.on else self.ON)

    def update(self, now: float, dt: float, signals: Any) -> None:
        bands = self.ingestion.multiband_fft_values
        if math.isfinite(float(bands.sum())):
            np.log1p(bands, out=self._log)
            self._sum_log += self._log
            self._sum += bands
            self._ticks += 1
        self._age += min(max(dt, 0.0), 0.1)
        if self._age >= STEP_S - 0.004 and self._ticks:
            self._step()
            self._sum_log.fill(0.0)
            self._sum.fill(0.0)
            self._ticks, self._age = 0, 0.0
        w = self._write
        self._time[w], self._value[w] = now, self.on
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:
            self._read = (self._read + 1) % self._cap
        due, last = self._wait - 0.5 * min(max(dt, 0.0), 0.05), -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0 and signals.loudness is not None:      # None until the music has reached the speakers
            signals.vocal_present = bool(self._value[last])


class VocalPresentAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `vocal_present` slot."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._vocal_present = VocalPresent(self.ingestion, self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._vocal_present.update(current_time, dt, self.signals)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_vocal_present"):                 # the base class resets once before this one is built
            self._vocal_present.reset()
