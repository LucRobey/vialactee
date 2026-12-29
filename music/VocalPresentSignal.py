"""
music/VocalPresentSignal.py - The truth-mirrored signal `vocal_present`: is someone singing, yes or no?

Promoted from the music lab on 2026-12-23 with the owner's approval, twice: the network on the 32 bands
(research/scoreboard/runs/2026-12-23_vocal_present_more_songs/PROPOSAL.md), then the same averaged with a second one that
hears finer notes (runs/2026-12-23_vocal_present_fine_notes/PROPOSAL.md). Since 2026-12-29 the two ears of music/FamilyEar.py
vote too, also approved (runs/2026-12-29_strict_present/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main
analyzer) and by every model built on it, which call `update()` once per tick after LoudnessSignal
and after both ears have listened.

    vocal_present   True when a voice is heard, False when not, None until the first audio has reached the speakers

How: two small networks with memory look at the sound 20 times a second, one at the 32 bands, one at 120 finer bands (quarter
tones from 180 to 4070 Hz, wider above). B_b is the front end's value of band b, <.> an average over STEP_S.

    x_b  = ( <ln(B_b + 1)> - m - mean_b ) / scale_b       the shape of the sound; m = 3 s average of the level
    wide   s = memory(x)                                  level = ln(mean over b of <B_b> + 1)
    fine   s = memory(F2(F1(x)))                          level = ln(mean over b of exp <ln(B_b + 1)>)
           F1, F2: small patterns (3 steps by 7 bands, then 3 by 5) looked for at every pitch, negative answers put to 0,
           the best of 3, then of 4 neighbours kept
    memory u = tanh(W x + w)                              48 values
           r, z = sigmoid(R u + r1 + R' h + r2), sigmoid(Z u + z1 + Z' h + z2)     what to forget, what to keep
           h = z h + (1 - z) tanh(N u + n1 + r (N' h + n2))   48 values of memory (a gated recurrent unit)
           s = v . h + v0
    vote   = ( s_wide + s_fine + e + 10 (L - 0.3) ) / 3   e = "voice" answer of the ear strict about false voices, L = level of the
                                                          voice, 0 to 1, mean of the two ears; above 0 means "rather yes"
    vocal_present   becomes yes when vote > ON, no again when vote <= OFF: high on purpose, and two limits so that it flickers less

Without the ears (a front end that lacks what they need): vocal_present = ( (s_wide + s_fine) / 2 > THRESHOLD ).

- the owner's rule: a voice reported where there is none is the worst mistake. On the check songs, in real time, that
  happens 4.0% of the time nobody sings (7 to 8% in four songs, Sugar among them), and 30% of the singing is missed (Where Is My
  Mind: 52%);
- it switches about 17 times a minute, more often than a voice does: a mode that reads it should not flash at each change;
- the weights (VocalPresentNet.npz, VocalPresentNotesNet.npz) were learned from 150 songs, among them 91 of the Jamendo
  corpus for singing voice detection (CC BY 4.0, https://zenodo.org/records/2585988): fit_final.py of the two runs;
- it is late by about half a second. While there is a look-ahead the answer is released LAG_S earlier. Nothing else uses
  the future.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np

STEP_S: float = 0.05
LEVEL_KEEP: float = math.exp(-STEP_S / 3.0)
THRESHOLD: float = 1.5
ON: float = 2.45
OFF: float = 1.95
LAG_S: float = 0.35
NET = Path(__file__).with_name("VocalPresentNet.npz")
NOTES_NET = Path(__file__).with_name("VocalPresentNotesNet.npz")


def _load(path: Path) -> Dict[str, np.ndarray]:
    with np.load(path) as d:
        return {k: d[k].astype(np.float64) for k in d.files}


class _Memory:
    """`memory` of the head of the file: takes one description of the sound per step, gives a score."""

    def __init__(self, net: Dict[str, np.ndarray]) -> None:
        h = len(net["out"])
        self._in_w, self._in_b = net["in_w"], net["in_b"]
        # one matrix and one bias for each of: forget, keep, new content
        self._u_w, self._h_w = net["u_w"].reshape(3, h, h), net["h_w"].reshape(3, h, h)
        self._u_b, self._h_b = net["u_b"].reshape(3, h), net["h_b"].reshape(3, h)
        self._out, self._out_b = net["out"], float(net["out_b"][0])
        self._u, self._h, self._part, self._forget, self._keep, self._new = (np.zeros(h) for _ in range(6))

    def reset(self) -> None:
        self._h.fill(0.0)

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

    def step(self, x: np.ndarray) -> float:
        np.dot(self._in_w, x, out=self._u)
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
        return float(self._out.dot(self._h)) + self._out_b


class _Patterns:
    """`F1` or `F2`: filters shared over the pitches, on the last three steps, then the best of `best` neighbours."""

    def __init__(self, weights: np.ndarray, bias: np.ndarray, bands: int, best: int) -> None:
        out, channels, steps, width = weights.shape
        self._edge = width // 2
        self._last = np.zeros((steps, bands + 2 * self._edge, channels))      # the last steps, with room for the edges
        views = np.lib.stride_tricks.sliding_window_view(self._last, width, axis=1)            # steps, bands, channels, width
        self._seen = views.transpose(1, 0, 3, 2)                                               # bands, steps, width, channels
        self._flat = np.zeros((bands, steps * width * channels))
        self._block = self._flat.reshape(self._seen.shape)
        self._w = np.ascontiguousarray(weights.transpose(2, 3, 1, 0).reshape(-1, out))
        self._b = bias
        self._all = np.zeros((bands, out))
        self._groups = self._all.reshape(bands // best, best, out)
        self.out = np.zeros((bands // best, out))

    def reset(self) -> None:
        self._last.fill(0.0)

    def step(self, x: np.ndarray) -> np.ndarray:
        for k in range(len(self._last) - 1):
            self._last[k] = self._last[k + 1]
        self._last[-1, self._edge:-self._edge] = x
        np.copyto(self._block, self._seen)
        np.dot(self._flat, self._w, out=self._all)
        self._all += self._b
        np.maximum(self._all, 0.0, out=self._all)
        return self._groups.max(axis=1, out=self.out)


class VocalPresentSignal:
    """Follows the bands at arrival time; writes the answer to the record at speaker time."""

    def __init__(self, ingestion: Any, lookahead_seconds: float, ears: Optional[Tuple[Any, Any]] = None) -> None:
        """ears: the ordinary and the strict FamilyEar, which have already listened when `update()` is called."""
        self.ingestion = ingestion
        self._ears = ears if ears is not None and all(e.available for e in ears) else None
        self.wait: float = max(0.0, float(lookahead_seconds) - LAG_S)
        net, notes = _load(NET), _load(NOTES_NET)
        n, m = len(net["mean"]), len(notes["mean"])
        self.available: bool = (len(getattr(ingestion, "multiband_fft_values", ())) == n
                                and len(getattr(ingestion, "note_bands", ())) == m)
        self._mean, self._scale, self._memory = net["mean"], net["scale"], _Memory(net)
        self._log, self._sum_log, self._sum, self._x = (np.zeros(n) for _ in range(4))
        self._n_mean, self._n_scale, self._n_memory = notes["mean"], notes["scale"], _Memory(notes)
        self._n_log, self._n_sum_log, self._n_x = (np.zeros(m) for _ in range(3))
        self._n_column = self._n_x.reshape(m, 1)
        self._f1 = _Patterns(notes["c1_w"], notes["c1_b"], m, 3)
        self._f2 = _Patterns(notes["c2_w"], notes["c2_b"], m // 3, 4)
        self.found = np.zeros(self._f2.out.size)
        self._found_view = self.found.reshape(self._f2.out.shape[::-1])      # pattern by pattern, as it was learned
        self._cap: int = max(16, int(lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap)
        self._value: np.ndarray = np.zeros(self._cap, dtype=bool)
        self.reset()

    def reset(self) -> None:
        for a in (self._sum_log, self._sum, self._n_sum_log):
            a.fill(0.0)
        for part in (self._memory, self._n_memory, self._f1, self._f2):
            part.reset()
        self._ticks = self._write = self._read = self._count = 0
        self._age, self._level, self.fine_level_3s = 0.0, -1.0, -1.0
        self.fine_level: float = 0.0
        self.stepped: bool = False                                  # this tick made a step
        self.score: float = -10.0
        self.on: bool = False

    @staticmethod
    def _follow(kept: float, level: float) -> float:
        return level if kept < 0.0 else LEVEL_KEEP * kept + (1.0 - LEVEL_KEEP) * level

    def _wide_step(self) -> float:
        self._level = self._follow(self._level, math.log(float(self._sum.mean()) / self._ticks + 1.0))
        np.divide(self._sum_log, self._ticks, out=self._x)
        self._x -= self._level
        self._x -= self._mean
        self._x /= self._scale
        return self._memory.step(self._x)

    def _fine_step(self) -> float:
        np.divide(self._n_sum_log, self._ticks, out=self._n_x)
        np.exp(self._n_x, out=self._n_log)
        self.fine_level = math.log(float(self._n_log.mean()))
        self.fine_level_3s = self._follow(self.fine_level_3s, self.fine_level)
        self._n_x -= self.fine_level_3s
        self._n_x -= self._n_mean
        self._n_x /= self._n_scale
        np.copyto(self._found_view, self._f2.step(self._f1.step(self._n_column)).T)
        return self._n_memory.step(self.found)

    def _vote(self) -> float:
        ear, strict = self._ears
        level = 0.5 * (ear.voice_level + strict.voice_level)
        return (2.0 * self.score + float(strict.out[1]) + 10.0 * (level - 0.3)) / 3.0

    def _listen(self, dt: float) -> None:
        bands, notes = self.ingestion.multiband_fft_values, self.ingestion.note_bands
        if math.isfinite(float(bands.sum()) + float(notes.sum())):       # a bad frame is skipped: it would stay in the memory
            np.log1p(bands, out=self._log)
            self._sum_log += self._log
            self._sum += bands
            np.log1p(notes, out=self._n_log)
            self._n_sum_log += self._n_log
            self._ticks += 1
        self._age += min(max(dt, 0.0), 0.1)
        self.stepped = self._age >= STEP_S - 0.004 and self._ticks > 0
        if self.stepped:
            self.score = 0.5 * (self._wide_step() + self._fine_step())
            self.on = self._vote() > (OFF if self.on else ON) if self._ears is not None else self.score > THRESHOLD
            self._sum_log.fill(0.0)
            self._sum.fill(0.0)
            self._n_sum_log.fill(0.0)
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
