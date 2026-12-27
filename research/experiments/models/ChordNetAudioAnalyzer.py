"""
research/experiments/models/ChordNetAudioAnalyzer.py - Candidate of the music lab: which chord is playing?

Run research/scoreboard/runs/2026-12-27_chord_net (work list M43). Fills `chord`: a major chord is its note ("G#"), a minor one
"G#:min", no chord "N"; None until the first audio has reached the speakers. 20 steps a second, each the mean of 3 ticks:

    x_i  = ln(1 + energy of semitone i) - level       80 semitones from E1 (41 Hz) to B7; level = ln of their mean, 3 s average
    for each root r of the 12:  the same small network with memory looks at the 69 semitones from r up
        v = tanh(A x[r : r+69] + a)     h_r = GRU(v, h_r)     (major_r, minor_r, none_r) = C h_r + c
    scores = 12 major, 12 minor, and the mean of none_r;  the chord said changes when another score leads by LEAD

So a chord is learned once for the 12 keys. Learned from what BTC (Park et al. 2019) says on 150 songs: learn.py / fit.py of the run.
The spectrum is computed here a second time, by wrapping process_raw_audio on this instance; at promotion it would be read from
AudioIngestion. Nothing of the future is used; while there is a look-ahead the answer is released LAG_S earlier.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

WEIGHTS = Path(__file__).resolve().parents[2] / "scoreboard" / "runs" / "2026-12-27_chord_net" / "chord.npz"
NAMES = ("E", "F", "F#", "G", "G#", "A", "A#", "B", "C", "C#", "D", "D#")          # the first band is an E
CHORDS = NAMES + tuple(n + ":min" for n in NAMES) + ("N",)
NONE = 24
SEMITONES, SPAN, LOWEST = 80, 69, 28                                               # LOWEST: E1 as a MIDI note
STEP_TICKS = 3
LEVEL_KEEP = math.exp(-0.05 / 3.0)
LEAD = 0.5
LAG_S = 0.3


def semitone_matrix(sample_rate: float, size: int) -> np.ndarray:
    """One triangle per semitone, from the semitone under to the semitone over, at least one frequency of the spectrum wide; area 1."""
    f, step = np.fft.rfftfreq(size, 1.0 / sample_rate), sample_rate / size
    c = 440.0 * 2.0 ** ((np.arange(LOWEST - 1, LOWEST + SEMITONES + 1) - 69) / 12.0)
    m = np.zeros((SEMITONES, len(f)))
    for i in range(SEMITONES):
        lo, mid, hi = min(c[i], c[i + 1] - step), c[i + 1], max(c[i + 2], c[i + 1] + step)
        m[i] = np.maximum(0.0, np.minimum((f - lo) / (mid - lo), (hi - f) / (hi - mid)))
        m[i] /= m[i].sum()
    return m


class Chord:
    def __init__(self, lookahead_seconds: float) -> None:
        self.wait = max(0.0, float(lookahead_seconds) - LAG_S)
        with np.load(WEIGHTS) as d:
            w = {k: d[k].astype(np.float64) for k in d.files}
        self._mean, self._scale = float(w["mean"][0]), float(w["scale"][0])
        h = w["out"].shape[1]
        self._in, self._in_b = w["in_w"].T.copy(), w["in_b"]
        self._u, self._u_b = [w["u_w"].reshape(3, h, h)[k].T.copy() for k in range(3)], w["u_b"].reshape(3, h)
        self._r, self._r_b = [w["h_w"].reshape(3, h, h)[k].T.copy() for k in range(3)], w["h_b"].reshape(3, h)
        self._out, self._out_b = w["out"].T.copy(), w["out_b"]
        self._x = np.zeros(SEMITONES)
        self._seen = np.lib.stride_tricks.sliding_window_view(self._x, SPAN)[:12]                    # a view: root, semitone
        self._block = np.zeros((12, SPAN))
        self._sum, self._tmp = np.zeros(SEMITONES), np.zeros(SEMITONES)
        self._v, self._h, self._part, self._forget, self._keep, self._new = (np.zeros((12, h)) for _ in range(6))
        self._three = np.zeros((12, 3))
        self.scores = np.zeros(25)
        self._cap = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time, self._value = np.zeros(self._cap), np.zeros(self._cap, dtype=np.int64)
        self.reset()

    def reset(self) -> None:
        for a in (self._sum, self._h, self.scores):
            a.fill(0.0)
        self._n = self._w = self._read = 0
        self._level, self.now = -1.0, NONE

    def _gate(self, k: int, into: np.ndarray) -> None:
        np.dot(self._v, self._u[k], out=into)
        into += self._u_b[k]
        np.dot(self._h, self._r[k], out=self._part)
        into += self._part
        into += self._r_b[k]
        np.clip(into, -50.0, 50.0, out=into)
        np.negative(into, out=into)
        np.exp(into, out=into)
        into += 1.0
        np.reciprocal(into, out=into)

    def _step(self) -> None:
        self._sum /= self._n
        level = math.log(float(np.expm1(self._sum, out=self._tmp).mean()) + 1.0)
        self._level = level if self._level < 0.0 else LEVEL_KEEP * self._level + (1.0 - LEVEL_KEEP) * level
        np.subtract(self._sum, self._level + self._mean, out=self._x)
        self._x /= self._scale
        np.copyto(self._block, self._seen)
        np.dot(self._block, self._in, out=self._v)
        self._v += self._in_b
        np.tanh(self._v, out=self._v)
        self._gate(0, self._forget)
        self._gate(1, self._keep)
        np.dot(self._h, self._r[2], out=self._part)
        self._part += self._r_b[2]
        self._part *= self._forget
        np.dot(self._v, self._u[2], out=self._new)
        self._new += self._u_b[2]
        self._new += self._part
        np.tanh(self._new, out=self._new)
        self._h *= self._keep
        np.subtract(1.0, self._keep, out=self._keep)
        self._new *= self._keep
        self._h += self._new
        np.dot(self._h, self._out, out=self._three)
        self._three += self._out_b
        s = self.scores
        s[:12], s[12:24], s[NONE] = self._three[:, 0], self._three[:, 1], self._three[:, 2].mean()
        best = int(s.argmax())
        if s[best] > s[self.now] + LEAD:
            self.now = best
        self._sum.fill(0.0)
        self._n = 0

    def hear(self, semitones: np.ndarray) -> None:
        if math.isfinite(float(semitones.sum())):                    # a bad frame would stay in the memory
            np.log1p(semitones, out=self._tmp)
            self._sum += self._tmp
            self._n += 1
            if self._n >= STEP_TICKS:
                self._step()

    def update(self, now: float, dt: float, signals: Any) -> None:
        self._time[self._w % self._cap], self._value[self._w % self._cap] = now, self.now
        self._w += 1
        self._read, last = max(self._read, self._w - self._cap), -1
        while self._read < self._w and now - self._time[self._read % self._cap] >= self.wait - 0.5 * min(max(dt, 0.0), 0.05):
            last = self._read % self._cap
            self._read += 1
        if last >= 0 and signals is not None and signals.loudness is not None:
            signals.chord = CHORDS[self._value[last]]


class ChordNetAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus `chord`."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._chord = Chord(self.lookahead_seconds)
        ing = self.ingestion
        original, window = ing.process_raw_audio, ing.hanning_window
        matrix = semitone_matrix(ing.sample_rate, ing.buffer_size) * (150.0 / (ing.buffer_size / 1024.0))
        self._semitones = np.zeros(SEMITONES)

        def heard(audio: np.ndarray) -> None:
            original(audio)
            np.dot(matrix, np.abs(np.fft.rfft(audio * window)), out=self._semitones)

        ing.process_raw_audio = heard

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_chord"):                          # the parent may call it while it is being built
            self._chord.reset()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._chord.hear(self._semitones)
        self._chord.update(current_time, dt, self.signals)
