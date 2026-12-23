"""Candidate of run 2026-12-23_vocal_present_fine_notes (work list M39): is someone singing, heard with finer notes.

The network in production reads 32 bands. This one adds a second network that reads 120 bands (quarter tones from 180 to
4070 Hz, wider above) and looks for the same small patterns at every pitch; the slot is True when the mean of the two scores is
above the production threshold. Formulas: PLAN.md of the run. Weights: net.npz in the run folder (fit_final.py).

The spectrum is computed here a second time, by wrapping process_raw_audio on this instance; at promotion it would be read from
the one music/AudioIngestion.py already has. Only past audio is used.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.VocalPresentSignal import LEVEL_KEEP, THRESHOLD, VocalPresentSignal

RUN = Path(__file__).resolve().parents[2] / "scoreboard" / "runs" / "2026-12-23_vocal_present_fine_notes"


class VocalPresentFine(VocalPresentSignal):
    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        with np.load(RUN / "net.npz") as d:
            n = {k: d[k].astype(np.float64) for k in d.files}
        used = np.flatnonzero(n["bank"].any(0))
        self._lo, self._hi = int(used[0]), int(used[-1]) + 1
        self._bank = n["bank"][:, self._lo:self._hi] * (150.0 / 4.0)
        self._f_mean, self._f_scale = n["mean"], n["scale"]
        # filters as one matrix each: (steps x bands x channels in) by (channels out)
        self._k1 = n["c1_w"][:, 0].reshape(len(n["c1_w"]), -1).T
        self._k2 = n["c2_w"].transpose(0, 2, 3, 1).reshape(len(n["c2_w"]), -1).T
        self._b1, self._b2 = n["c1_b"], n["c2_b"]
        self._w = {k: n[k] for k in ("in_w", "in_b", "u_w", "u_b", "h_w", "h_b", "out", "out_b")}
        self._bands = len(self._f_mean)
        super().__init__(ingestion, lookahead_seconds)
        if self.available and hasattr(ingestion, "process_raw_audio"):
            original, window = ingestion.process_raw_audio, ingestion.hanning_window

            def heard(audio: Any) -> None:
                original(audio)
                x = np.abs(np.fft.rfft(audio * window)[self._lo:self._hi])
                if math.isfinite(float(x.sum())):
                    self.hear(self._bank.dot(x))
            ingestion.process_raw_audio = heard

    def reset(self) -> None:
        super().reset()
        self._f_sum = np.zeros(self._bands)
        self._f_ticks, self._f_level = 0, -1.0
        self._x3 = np.zeros((3, self._bands + 6))                    # the last three steps, with room for the edges
        self._y3 = np.zeros((3, self._bands // 3 + 4, len(self._b1)))
        self._f_h = np.zeros(len(self._w["out"]))
        self.fine_score = self.wide_score = -10.0

    def hear(self, bands: np.ndarray) -> None:
        self._f_sum += np.log1p(bands)
        self._f_ticks += 1

    def _step(self) -> None:
        super()._step()
        self.wide_score = self.score
        if self._f_ticks:
            self._fine_step()
        self.score = 0.5 * (self.wide_score + self.fine_score)
        self.on = self.score > THRESHOLD

    def _fine_step(self) -> None:
        w, x = self._w, self._f_sum / self._f_ticks
        self._f_sum.fill(0.0)
        self._f_ticks = 0
        level = math.log(float(np.exp(x).mean()))
        self._f_level = level if self._f_level < 0.0 else LEVEL_KEEP * self._f_level + (1.0 - LEVEL_KEEP) * level
        self._x3[:-1] = self._x3[1:]
        self._x3[-1, 3:-3] = (x - self._f_level - self._f_mean) / self._f_scale
        v = np.lib.stride_tricks.sliding_window_view(self._x3, 7, axis=1).transpose(1, 0, 2).reshape(self._bands, -1)
        y = np.maximum(v @ self._k1 + self._b1, 0.0).reshape(self._bands // 3, 3, -1).max(1)
        self._y3[:-1] = self._y3[1:]
        self._y3[-1, 2:-2] = y
        v = np.lib.stride_tricks.sliding_window_view(self._y3, 5, axis=1).transpose(1, 0, 3, 2).reshape(len(y), -1)
        y = np.maximum(v @ self._k2 + self._b2, 0.0).reshape(len(y) // 4, 4, -1).max(1)
        u, h, n = np.tanh(w["in_w"] @ y.T.reshape(-1) + w["in_b"]), self._f_h, len(self._f_h)
        a, b = (w["u_w"] @ u + w["u_b"]).reshape(3, n), (w["h_w"] @ h + w["h_b"]).reshape(3, n)
        r, z = 1.0 / (1.0 + np.exp(-(a[0] + b[0]))), 1.0 / (1.0 + np.exp(-(a[1] + b[1])))
        self._f_h = z * h + (1.0 - z) * np.tanh(a[2] + r * b[2])
        self.fine_score = float(w["out"] @ self._f_h) + float(w["out_b"][0])


class VocalPresentFineAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer with the finer `vocal_present`."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._vocal_present = VocalPresentFine(self.ingestion, self.lookahead_seconds)
