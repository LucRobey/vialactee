"""
music/VocalPresentSignal.py - The truth-mirrored signal `vocal_present`: is someone singing, yes or no?

Promoted from the music lab on 2026-12-23 with the owner's approval
(research/scoreboard/runs/2026-12-23_vocal_present_more_songs/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main
analyzer) and by every model built on it, which call `update()` once per tick after LoudnessSignal.

    vocal_present   True when a voice is heard, False when not, None until the first audio has reached the speakers

How: a small network with memory looks at the 32 bands 20 times a second. B_b is the front end's value of band b, <.> an
average over STEP_S.

    x_b  = ( <ln(B_b + 1)> - m - mean_b ) / scale_b       the shape of the sound; m = 3 s average of ln(mean over b of <B_b> + 1)
    u    = tanh(W x + w)                                  48 values
    r, z = sigmoid(R u + r1 + R' h + r2), sigmoid(Z u + z1 + Z' h + z2)          what to forget, what to keep
    h    = z h + (1 - z) tanh(N u + n1 + r (N' h + n2))   48 values of memory (a gated recurrent unit)
    vocal_present = ( v . h + v0 > THRESHOLD )            above 0 means "rather yes"; the threshold is high on purpose

- the owner's rule: a voice reported where there is none is the worst mistake. On the check songs that happens 6.6% of the
  time nobody sings, and 33% of the singing is missed (Where Is My Mind: 72%);
- it switches more often than a voice does: a mode that reads it should not flash at each change;
- the weights (VocalPresentNet.npz) were learned from 150 songs, among them 91 of the Jamendo corpus for singing voice
  detection (CC BY 4.0, https://zenodo.org/records/2585988): runs/2026-12-23_vocal_present_more_songs/fit_final.py;
- it is late by about half a second. While there is a look-ahead the answer is released LAG_S earlier. Nothing else uses
  the future.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

STEP_S: float = 0.05
LEVEL_KEEP: float = math.exp(-STEP_S / 3.0)
THRESHOLD: float = 1.5
LAG_S: float = 0.35
NET = Path(__file__).with_name("VocalPresentNet.npz")


class VocalPresentSignal:
    """Follows the 32 bands at arrival time; writes the answer to the record at speaker time."""

    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.wait: float = max(0.0, float(lookahead_seconds) - LAG_S)
        with np.load(NET) as d:
            net = {k: d[k].astype(np.float64) for k in d.files}
        n, h = len(net["mean"]), len(net["out"])
        self.available: bool = len(getattr(ingestion, "multiband_fft_values", ())) == n
        self._mean, self._scale, self._in_w, self._in_b = net["mean"], net["scale"], net["in_w"], net["in_b"]
        # one matrix and one bias for each of: forget, keep, new content
        self._u_w, self._h_w = net["u_w"].reshape(3, h, h), net["h_w"].reshape(3, h, h)
        self._u_b, self._h_b = net["u_b"].reshape(3, h), net["h_b"].reshape(3, h)
        self._out, self._out_b = net["out"], float(net["out_b"][0])
        self._log, self._sum_log, self._sum, self._x = (np.zeros(n) for _ in range(4))
        self._u, self._h, self._part, self._forget, self._keep, self._new = (np.zeros(h) for _ in range(6))
        self._cap: int = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap)
        self._value: np.ndarray = np.zeros(self._cap, dtype=bool)
        self.reset()

    def reset(self) -> None:
        for a in (self._sum_log, self._sum, self._h):
            a.fill(0.0)
        self._ticks = self._write = self._read = self._count = 0
        self._age, self._level = 0.0, -1.0
        self.score: float = -10.0
        self.on: bool = False

    def _gate(self, k: int, into: np.ndarray) -> None:
        """into = sigmoid(U_k u + a_k + H_k h + b_k)"""
        np.dot(self._u_w[k], self._u, out=into)
        into += self._u_b[k]
        np.dot(self._h_w[k], self._h, out=self._part)
        into += self._part
        into += self._h_b[k]
        np.clip(into, -50.0, 50.0, out=into)
        np.negative(into, out=into)
        np.exp(into, out=into)
        into += 1.0
        np.reciprocal(into, out=into)

    def _step(self) -> None:
        level = math.log(float(self._sum.mean()) / self._ticks + 1.0)
        self._level = level if self._level < 0.0 else LEVEL_KEEP * self._level + (1.0 - LEVEL_KEEP) * level
        np.divide(self._sum_log, self._ticks, out=self._x)
        self._x -= self._level
        self._x -= self._mean
        self._x /= self._scale
        np.dot(self._in_w, self._x, out=self._u)
        self._u += self._in_b
        np.tanh(self._u, out=self._u)
        self._gate(0, self._forget)
        self._gate(1, self._keep)
        np.dot(self._h_w[2], self._h, out=self._part)
        self._part += self._h_b[2]
        self._part *= self._forget
        np.dot(self._u_w[2], self._u, out=self._new)
        self._new += self._u_b[2]
        self._new += self._part
        np.tanh(self._new, out=self._new)
        self._h *= self._keep
        np.subtract(1.0, self._keep, out=self._keep)
        self._new *= self._keep
        self._h += self._new
        self.score = float(self._out.dot(self._h)) + self._out_b
        self.on = self.score > THRESHOLD

    def _listen(self, dt: float) -> None:
        bands = self.ingestion.multiband_fft_values
        if math.isfinite(float(bands.sum())):               # a bad frame is skipped: it would stay in the memory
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

    def update(self, now: float, dt: float, signals: Any) -> None:
        """One tick: listen to the audio that has just arrived, then write what the speakers are playing now."""
        if not self.available:
            return
        self._listen(dt)
        w = self._write
        self._time[w], self._value[w] = now, self.on
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:                                                       # full: forget the oldest
            self._read = (self._read + 1) % self._cap

        due, last = self.wait - 0.5 * min(max(dt, 0.0), 0.05), -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0 and signals.loudness is not None:              # None until the music has reached the speakers
            signals.vocal_present = bool(self._value[last])
