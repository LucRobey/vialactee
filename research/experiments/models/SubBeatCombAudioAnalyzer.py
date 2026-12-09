"""SubBeatCombAudioAnalyzer - the main analyzer with a tempo comb that welcomes sub-beat hits (work list M23).

Production's comb for a tempo (music/comb_kernels.py) is +1 in a narrow window around each beat and -1 everywhere
else, so a hit on an eighth or a sixteenth note counts against that tempo and for double tempo. The candidate keeps
a second tempo, found with a comb that also has a smaller positive tooth on the half-beats (weight HALF) and,
optionally, on the quarter-beats (weight QUARTER):

    c(phi) = w_j * (1 - d_j(phi) / width_j)   within width_j of tooth j,   -1 elsewhere
    teeth: phi = 0 (w = 1, width 0.10), phi = 1/2 (w = HALF, width 0.10), phi = 1/4 and 3/4 (w = QUARTER, width 0.06)

centred and scaled to unit length like production's comb (phi = position within the beat: 0 on the beat, 1/2 on the
"and"). That tempo, B_m, is found by the same search as production's (scout over the 100 tempo classes with the
125 BPM preference, then the judge between half, same and double) on the same 5 s onset window, right after
production's own sweep.

What it is used for (MODE, research knob SBC_MODE):
- "report": `effective_bpm` (the `bpm` slot) is B_m; production's beats are untouched.
- "fold"  : the same, and the beat planner's period follows B_m brought to the octave of production's tempo B
            (B_m * 2^round(log2(B / B_m))): a tempo that is not an octave of B is corrected, while the beats keep
            production's speed, so no hit is skipped and M20 still picks the half on doubled songs.
- "all"   : the comb replaces production's for everything (grade 1).

Research knobs read from the environment while tuning (SBC_HALF, SBC_QUARTER, SBC_MODE, SBC_REPORT_HALF); the
defaults are the graded settings.
"""
from __future__ import annotations

import math
import os

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

HALF: float = float(os.environ.get("SBC_HALF", "0.5"))
QUARTER: float = float(os.environ.get("SBC_QUARTER", "0.0"))
MODE: str = os.environ.get("SBC_MODE", "fold")
REPORT_HALF: bool = os.environ.get("SBC_REPORT_HALF", "0") == "1"   # also let the octave judge halve B_m
OCTAVE_TOL: float = float(os.environ.get("SBC_TOL", "0.08"))       # within 6% of an octave of B: "an octave"
DISAGREE_TAU_S: float = float(os.environ.get("SBC_TAU", "8.0"))     # memory of the disagreement, seconds
DISAGREE_SHARE: float = 0.5                                          # over most of that memory
WIDTH: float = 0.10
WIDTH_Q: float = 0.06


def metrical_bank(bpm: float, fps: float, M: int, half: float, quarter: float) -> np.ndarray:
    """Comb matrix (one row per phase offset) like comb_kernels.build_dense_phase_bank, with sub-beat teeth."""
    tau = 60.0 * fps / max(1.0, bpm)
    p_max = max(1, int(np.ceil(tau)))
    idx = np.arange(M, dtype=np.float64) - (M - 1.0)
    phi = ((idx[None, :] + np.arange(p_max)[:, None]) % tau) / tau          # position within the beat, 0..1
    vals = np.full((p_max, M), -1.0)
    teeth = [(0.0, 1.0, WIDTH), (0.5, half, WIDTH)]
    if quarter > 0.0:
        teeth += [(0.25, quarter, WIDTH_Q), (0.75, quarter, WIDTH_Q)]
    for centre, w, width in teeth:
        if w <= 0.0:
            continue
        d = np.abs(phi - centre)
        d = np.minimum(d, 1.0 - d)
        m = d < width
        vals[m] = np.maximum(np.where(vals[m] < 0.0, -np.inf, vals[m]), w * (1.0 - d[m] / width))
    vals -= vals.mean(axis=1, keepdims=True)
    vals /= np.sqrt(np.sum(vals ** 2, axis=1, keepdims=True)) + 1e-6
    return vals


class SubBeatCombAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production plus a second tempo found with a comb whose half- and quarter-beat teeth are positive."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._plain = self.templates
        self._metrical = {b: metrical_bank(float(b), self.odf_fps, self.M, HALF, QUARTER) for b in self._plain}
        self._m_buf = {b: np.zeros(t.shape[0]) for b, t in self._metrical.items()}
        self._m_reset()

    def _m_reset(self) -> None:
        self._bm = 120.0                     # the tempo found with the new comb
        self._m_conf = 0.0
        self._m_sweeps = 0
        self._m_class = int(round((math.log2(120.0 / 60.0) % 1.0) * self.num_classes)) % self.num_classes
        self._b_saved = None
        self._dis = 0.0                      # share of the recent time B_m was not an octave of B

    def reset(self):
        super().reset()
        if hasattr(self, "_plain"):
            self._m_reset()

    # ------------------------------------------------------------------ the second tempo
    def _m_score(self, bpm_k: int, norm: float) -> float:
        p = self._m_buf[bpm_k]
        np.dot(self._metrical[bpm_k], self.y_centered, out=p)
        return float(np.max(p)) / norm

    def _m_sweep(self) -> None:
        """Production's scout and dyadic judge, on the same window, with the new comb and its own state."""
        y = self.y_centered
        norm = float(np.sqrt(np.dot(y, y))) + 1e-6
        thr = self.config.moderate_confidence_threshold
        locked = self._m_sweeps >= 4 and self._m_conf >= thr
        idxs = self.class_neighbors[self._m_class] if locked else range(self.num_classes)
        best, best_idx = -float("inf"), self._m_class
        for idx in idxs:
            k = int(self.scout_rounded_bpms[idx])
            if k in self._metrical:
                s = self._m_score(k, norm) * float(self.scout_priors[idx])
                if s > best:
                    best, best_idx = s, idx
        base = 60.0 * (2.0 ** float(self.class_grid[best_idx]))
        bj, bb, bp = -float("inf"), self._bm, 0.0
        for mult in (0.5, 1.0, 2.0):
            cand = base * mult
            if self.bpm_min <= cand <= self.bpm_max:
                k = int(round(cand))
                if k in self._metrical:
                    sp = self._m_score(k, norm)
                    w = sp * (0.5 + 0.5 * math.exp(-0.5 * ((cand - self.human_prior_center) / self.human_prior_sigma) ** 2))
                    if locked and abs(math.log2(cand / self._bm)) > 0.4:
                        w /= 1.20
                    if w > bj:
                        bj, bb, bp = w, cand, sp
        self._m_conf = bp
        if bp >= thr:
            self._bm = bb
            self._m_class = int(round((math.log2(bb / 60.0) % 1.0) * self.num_classes)) % self.num_classes
            self._m_sweeps += 1

    def _run_tempo_and_phase_sweep(self, dt, is_strong_peak):
        if MODE == "all":
            self.templates = self._metrical
            try:
                super()._run_tempo_and_phase_sweep(dt, is_strong_peak)
            finally:
                self.templates = self._plain
            self._bm = self.bpm
            return
        super()._run_tempo_and_phase_sweep(dt, is_strong_peak)
        if self.time_since_sweep == 0.0 and float(np.sqrt(np.mean(self.odf_buffer[-self.M:] ** 2))) >= 1.0:
            self._m_sweep()

    # ------------------------------------------------------------------ hand the tempo to the planner
    def _planner_bpm(self) -> float:
        """Production's tempo B, unless B_m has not been an octave of B over most of the last DISAGREE_TAU_S
        seconds: then B_m brought to B's octave."""
        b = float(self.bpm)
        if MODE != "fold" or self._m_sweeps < 4:
            return b
        r = math.log2(b / self._bm)
        off = abs(r - round(r)) > OCTAVE_TOL
        self._dis += ((1.0 if off else 0.0) - self._dis) / (DISAGREE_TAU_S * 60.0)
        if self._dis <= DISAGREE_SHARE or not off:
            return b
        return self._bm * 2.0 ** round(r)

    def _advance_speaker_flywheel(self, current_time, dt):
        super()._advance_speaker_flywheel(current_time, dt)
        self._b_saved = self.bpm
        self.bpm = self._planner_bpm()         # read by the planner (BeatPlanner.play) right after this call

    def _compute_rhythm_salience(self, fps_ratio):
        if self._b_saved is not None:
            self.bpm = self._b_saved           # production's tempo back for everything else
            self._b_saved = None
        super()._compute_rhythm_salience(fps_ratio)

    @property
    def effective_bpm(self) -> float:
        if MODE == "all" or self._m_sweeps < 4:
            return self._octave.report(self.bpm)
        if REPORT_HALF and self._bm >= 140.0:
            return self._octave.report(self._bm) if self._octave.half else self._bm
        return float(self._bm)
