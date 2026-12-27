"""
research/experiments/models/HatNetAudioAnalyzer.py - Candidate of the music lab: when is a hi-hat hit?

Run research/scoreboard/runs/2026-12-27_hat_net (work list M41). The network that fills `snare` (music/SnareSignal.py) learned five drums
at once and only its snare answer was kept. This candidate reads the hi-hat answer from the same 48 memory cells h:

    score = c.h + d        (49 numbers more, hat.npz in the run folder; no second network)

A hit is declared when the score is over THRESHOLD and stops rising, at least APART_S after the one before; its instant is LATE + 1 ticks
ago. The slot gets its strength when the speakers reach that instant, or at once when there is no look-ahead. Strength: level of the bands
from 8 to 16 kHz against the loudest recent hit.

Reads the private memory of SnareSignal (`_h`): at promotion that becomes a proper hand-over. Fixed-size arrays only (AXIOM-02).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from music.BandKickSignals import band_centres_hz
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.SnareSignal import LATE, LOUD_FALL_S, QUEUE

WEIGHTS: Path = Path(__file__).resolve().parents[2] / "scoreboard" / "runs" / "2026-12-27_hat_net" / "hat.npz"
THRESHOLD: float = math.log(0.70 / 0.30)     # a probability of 0.70
APART_S: float = 0.07                        # two hi-hats are at least this far apart: sixteenths up to 210 BPM
SIZZLE_HZ = (8000.0, 16000.0)


class Hat:
    def __init__(self, nb_bands: int, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        with np.load(WEIGHTS) as d:
            self._out, self._out_b = d["out"].astype(np.float64), float(d["out_b"][0])
        self._lo, self._hi = (int(i) for i in np.searchsorted(band_centres_hz(nb_bands), SIZZLE_HZ))
        self._sizzle = np.zeros(LATE + 4)
        self._q_t, self._q_s = np.zeros(QUEUE), np.zeros(QUEUE)
        self.reset()

    def reset(self) -> None:
        for a in (self._sizzle, self._q_t, self._q_s):
            a.fill(0.0)
        self._ticks, self._loud = 0, 0.0
        self.score = self._before = -20.0
        self._last, self._start = -1e9, -1.0
        self._w = self._r = 0

    def update(self, now: float, dt: float, bands: Any, memory: np.ndarray, signals: Any) -> None:
        self._before, self.score = self.score, float(np.dot(self._out, memory)) + self._out_b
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


class HatNetAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus `hat`, read from the memory of the snare network."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._hat = Hat(self.nb_bands, self.lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_hat"):                            # the parent may call it while it is being built
            self._hat.reset()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._hat.update(current_time, dt, self.ingestion.multiband_fft_values, self._snare._h, self.signals)
