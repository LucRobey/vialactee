"""AccentCombAudioAnalyzer - the main analyzer, whose tempo is corrected by a comb shaped like the music (work list M26).

The comb: production's comb (music/comb_kernels.py) is +1 near the beat and -1 elsewhere. This one has, at each
1/16 of the beat, the mean onset measured there on the open songs (run 2026-12-09_accent_comb, profile.py; the beat
= 1, the "and" = 0.47, the sixteenths 0.10 to 0.15), interpolated between those points, centred and scaled to
length 1 like production's.

Every 0.5 s (30 ticks) of arrival time, on production's own faded 5 s onset window, a search without memory (scout
over the 100 tempo classes with the 125 BPM preference, then half / same / double) gives the comb's tempo C.

    off  = 1 if C is more than 6% from an octave of production's tempo B, else 0        (each search)
    D   <- D + (off - D) / 16                                                            (16 searches = 8 s)
    fix  = (off and D > 0.5)

While fix holds, the reported tempo (`effective_bpm`, the `bpm` slot) is C, and the beat planner's period is C
brought to the octave of B (the beats keep production's speed, so no hit is skipped). Otherwise everything is
production's: its tempo, its halving (M08), its beats. Lessons of run 2026-12-09_subbeat_comb (M23): reporting a new
tempo everywhere lost the halving of doubled slow songs; planning at a slow tempo lost Sucker for Pain's beats.
"""
from __future__ import annotations

import math

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

PROFILE = (1.0, 0.301, 0.081, 0.065, 0.101, 0.091, 0.073, 0.128, 0.469, 0.177, 0.075, 0.078, 0.154, 0.112, 0.076, 0.249)
SEARCH_TICKS: int = 30           # a search every 0.5 s
OCTAVE_TOL: float = 0.08         # within 0.08 octave (about 6%) of an octave of B: agrees
MEMORY: float = 16.0             # searches in the disagreement memory (8 s)
SHARE: float = 0.5               # disagreement over most of that memory


def accent_bank(bpm: float, fps: float, M: int) -> np.ndarray:
    """One row per phase offset: the profile read at each position within the beat, centred, unit length."""
    P = np.asarray(PROFILE, dtype=np.float64)
    L = len(P)
    tau = 60.0 * fps / max(1.0, bpm)
    rows = max(1, int(math.ceil(tau)))
    idx = np.arange(M, dtype=np.float64) - (M - 1.0)
    phi = ((idx[None, :] + np.arange(rows)[:, None]) % tau) / tau * L
    i0 = np.floor(phi).astype(int) % L
    f = phi - np.floor(phi)
    v = P[i0] * (1.0 - f) + P[(i0 + 1) % L] * f
    v -= v.mean(axis=1, keepdims=True)
    v /= np.sqrt(np.sum(v ** 2, axis=1, keepdims=True)) + 1e-9
    return v


class AccentCombAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production, with its tempo corrected where a comb shaped like the music persistently disagrees by more
    than an octave."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._acc = {b: accent_bank(float(b), self.odf_fps, self.M) for b in self.templates}
        self._acc_buf = {b: np.zeros(t.shape[0]) for b, t in self._acc.items()}
        self._w = np.zeros(self.M)
        self._acc_reset()

    def _acc_reset(self) -> None:
        self._c = 0.0                 # the comb's tempo
        self._D = 0.0                 # disagreement memory
        self._fix = False
        self._tick = 0
        self._b_saved = None

    def reset(self):
        super().reset()
        if hasattr(self, "_acc"):
            self._acc_reset()

    def _match(self, bpm: float) -> float:
        k = int(round(bpm))
        if k not in self._acc:
            return -1.0
        p = self._acc_buf[k]
        np.dot(self._acc[k], self._w, out=p)
        return float(np.max(p))

    def _prior(self, b: float) -> float:
        return 0.5 + 0.5 * math.exp(-0.5 * ((b - self.human_prior_center) / self.human_prior_sigma) ** 2)

    def _search(self) -> None:
        y = self.odf_buffer[-self.M:]
        if float(np.sqrt(np.mean(y ** 2))) < 1.0:
            return
        np.multiply(y, self.decay_curve, out=self._w)
        self._w -= self._w.mean()
        self._w /= float(np.sqrt(np.dot(self._w, self._w))) + 1e-9
        best, bi = -9.0, 0
        for i in range(self.num_classes):
            b = float(self.scout_rounded_bpms[i])
            s = self._match(b) * float(self.scout_priors[i])
            if s > best:
                best, bi = s, i
        base = 60.0 * 2.0 ** float(self.class_grid[bi])
        bj, c = -9.0, base
        for m in (0.5, 1.0, 2.0):
            cand = base * m
            if self.bpm_min <= cand <= self.bpm_max:
                s = self._match(cand) * self._prior(cand)
                if s > bj:
                    bj, c = s, cand
        self._c = c
        r = math.log2(float(self.bpm) / c)
        off = abs(r - round(r)) > OCTAVE_TOL
        self._D += ((1.0 if off else 0.0) - self._D) / MEMORY
        self._fix = off and self._D > SHARE

    def _run_tempo_and_phase_sweep(self, dt, is_strong_peak):
        super()._run_tempo_and_phase_sweep(dt, is_strong_peak)
        self._tick += 1
        if self._tick % SEARCH_TICKS == 0:
            self._search()

    def _advance_speaker_flywheel(self, current_time, dt):
        super()._advance_speaker_flywheel(current_time, dt)
        if self._fix:
            self._b_saved = self.bpm
            self.bpm = self._c * 2.0 ** round(math.log2(float(self.bpm) / self._c))   # read by the planner next

    def _compute_rhythm_salience(self, fps_ratio):
        if self._b_saved is not None:
            self.bpm = self._b_saved
            self._b_saved = None
        super()._compute_rhythm_salience(fps_ratio)

    @property
    def effective_bpm(self) -> float:
        return float(self._c) if self._fix else self._octave.report(self.bpm)
