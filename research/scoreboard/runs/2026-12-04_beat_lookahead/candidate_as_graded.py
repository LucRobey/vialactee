"""
research/experiments/models/LookaheadBeatAudioAnalyzer.py - Candidate of the music lab: beats planned on the onsets.

Run research/scoreboard/runs/2026-12-04_beat_lookahead (work list M18). Production model with one thing changed: the
beats (`is_beat`, copied by the Listener into `beat`) and the beat phase the modes read to anticipate the next beat.

Production places a beat each time a phase flywheel wraps; the flywheel is steered by a 5 s window weighted toward
the newest audio, which is 5 s after what the speakers play. This candidate plans the beats on the onsets instead,
while the audio arrives, and plays them when the speakers reach them:

- Onset stream: the rise of the 32 bands summed (the analyzer's dE), divided by its running spread (about 4 s).
- Beat period: production's tempo, unless another period makes the onsets of the last 10 s at least 1.2 times more
  regular (comb of the autocorrelation at 1 to 4 periods) and is not production's tempo, its double or its half;
  then that period, at the octave closest to production's tempo. Checked every half second.
- Planner (dynamic programming): score of a beat at tick k, C[k] = o[k] + max over earlier beats p of
  (C[p] - ALPHA * log((k - p) / T)^2), p between 2 and 0.5 periods before k. Every half second the best chain of
  beats ending in the last period is traced back, and the beats heard at least LAG_S before are committed.
- A committed beat fires when the speakers reach it (same delay as production's flywheel, latency compensation
  included). The phase goes from 0 at a beat to 1 at the next committed one.

Settings chosen on the ten open tracks by research/scoreboard/runs/2026-12-04_beat_lookahead/tune_beat.py.
Real-time (AXIOM-02): every array is created in __init__ and updated in place.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.RhythmConfig import RhythmConfig

FPS: float = 60.0
NORM_S: float = 4.0            # running spread of the onset stream over about this long
ALPHA: float = 100.0           # how much a beat interval that differs from the period costs (log-ratio squared)
LO_R, HI_R = 0.5, 2.0          # a beat looks for the previous one between 0.5 and 2 periods back
LAG_S: float = 3.0             # a beat is committed once this much audio after it has been heard
EVERY: int = 30                # ticks between two commits, and between two tempo checks
MIN_GAP_R: float = 0.4         # two committed beats are at least 0.4 period apart
TEMPO_WIN_S: float = 10.0      # the tempo check looks at the onsets of the last 10 s
TEMPO_RATIO: float = 1.2       # another period must be this much more regular than production's
TEMPO_START: int = 300         # first tempo check after this many ticks
HARM: int = 4                  # comb: autocorrelation at 1..4 periods
OCTAVE_TOL: float = 0.06       # within this many octaves of an octave of production's tempo: the same tempo
BPM_LO, BPM_HI = 40.0, 240.0   # production's tempo is read within these bounds
T_MIN, T_MAX = 15.0, 90.0      # beat period bounds, in ticks
GRID_BPM = np.arange(60.0, 200.5, 1.0)
RING: int = 1024               # ticks kept (tempo window 600, planner window under 400)
QUEUE: int = 256               # committed beats waiting for the speakers


class LookaheadBeatAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model; the beats are planned on the onsets with the look-ahead."""

    def __init__(self, ingestion: Any = None, infos: Optional[Dict[str, Any]] = None,
                 config: Optional[RhythmConfig] = None) -> None:
        super().__init__(ingestion=ingestion, infos=infos, config=config)
        self._o = np.zeros(2 * RING)            # normalised onset, written twice so any window is contiguous
        self._C = np.zeros(2 * RING)            # planner score
        self._P = np.full(RING, -1, dtype=np.int64)
        self._T = np.zeros(RING)                # period used at each tick
        self._tt = np.zeros(RING)               # arrival time of each tick
        self._gmax = int(round(HI_R * T_MAX)) + 1
        self._log_desc = np.log(np.arange(self._gmax, 0, -1, dtype=np.float64))   # log of gaps, longest first
        self._v = np.zeros(self._gmax)
        self._win = int(TEMPO_WIN_S * FPS)
        self._x = np.zeros(self._win)
        self._nlag = int(HARM * T_MAX) + 2
        self._r = np.zeros(self._nlag + 1)
        grid_T = 60.0 * FPS / GRID_BPM
        self._grid_T = grid_T
        L = grid_T[:, None] * np.arange(1, HARM + 1)[None, :]
        self._g0 = np.floor(L).astype(np.int64)
        self._g1 = self._g0 + 1
        self._gf = L - self._g0
        self._gs = np.zeros(len(grid_T))
        self._ga = np.zeros(self._g0.shape)
        self._gb = np.zeros(self._g0.shape)
        self._chain = np.zeros(RING, dtype=np.int64)
        self._q = np.zeros(QUEUE)
        self._lb_reset()

    def _lb_reset(self) -> None:
        self._prod_count = 0                    # production's flywheel beats (its lock test reads them)
        self._n = 0
        self._m = self._var = 0.0
        self._o.fill(0.0); self._C.fill(0.0); self._P.fill(-1); self._T.fill(0.0); self._tt.fill(0.0)
        self._own_T: Optional[float] = None
        self._bound = 0
        self._last_beat_tick = -1
        self._q_r = self._q_n = 0
        self._last_fired: Optional[float] = None   # speaker-clock time of the latest beat played
        self._plan_phase = 0.0
        self._plan_bpm = 120.0

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_q"):
            self._lb_reset()

    # ------------------------------------------------------------------ arrival time

    def _tempo_check(self, k: int, Tp: float) -> None:
        """Replace production's period when the onsets are clearly more regular at another one (not an octave)."""
        n = min(k + 1, self._win)
        x = self._x[:n]
        s = (k + 1 - n) % RING
        np.copyto(x, self._o[s:s + n])
        x -= x.mean()
        e = float(np.dot(x, x)) + 1e-9
        r = self._r
        top = min(self._nlag, n - 1)
        for L in range(top + 1):
            r[L] = float(np.dot(x[L:], x[:n - L])) / e
        # production's period, harmonics while they fit in the window (as many as fit)
        sp, c = 0.0, 0
        for h in range(1, HARM + 1):
            Lf = h * Tp
            l0 = int(Lf)
            if l0 + 1 >= n or l0 + 1 > top:
                break
            fr = Lf - l0
            sp += (1 - fr) * r[l0] + fr * r[l0 + 1]
            c += 1
        sp = sp / max(c, 1)
        ga, gb = self._ga, self._gb
        np.take(r, self._g0, out=ga)
        np.take(r, self._g1, out=gb)
        gb -= ga
        gb *= self._gf
        ga += gb
        np.mean(ga, axis=1, out=self._gs)
        j = int(np.argmax(self._gs))
        Tb = float(self._grid_T[j])
        q = math.log2(Tb / Tp)
        octave = abs(q - round(q)) < OCTAVE_TOL
        if not octave and self._gs[j] > TEMPO_RATIO * max(sp, 1e-3):
            self._own_T = Tb * 2.0 ** round(math.log2(Tp / Tb))
        else:
            self._own_T = None

    def _plan(self, now: float) -> None:
        """One arrival tick of the planner."""
        k = self._n
        w = k % RING
        # onset, normalised by its running spread
        x = float(np.sum(self.dE))
        a = 1.0 / (NORM_S * FPS)
        self._m += a * (x - self._m)
        self._var += a * (x * x - self._var)
        o = x / (math.sqrt(max(self._var, 1e-12)) + 1e-9)
        self._o[w] = o; self._o[w + RING] = o
        self._tt[w] = now
        # period
        Tp = 60.0 * FPS / min(BPM_HI, max(BPM_LO, float(self.bpm)))
        if k % EVERY == 0 and k >= TEMPO_START:
            self._tempo_check(k, Tp)
        T = Tp if self._own_T is None else self._own_T
        T = min(T_MAX, max(T_MIN, T))
        self._T[w] = T
        # planner score
        hi = k - int(round(LO_R * T))
        lo = max(0, k - int(round(HI_R * T)))
        if hi >= lo and hi >= 0:
            cnt = hi - lo + 1
            i0 = self._gmax - (k - lo)
            v = self._v[:cnt]
            np.subtract(self._log_desc[i0:i0 + cnt], math.log(T), out=v)
            np.multiply(v, v, out=v)
            v *= -ALPHA
            s = lo % RING
            v += self._C[s:s + cnt]
            j = int(np.argmax(v))
            c = o + float(v[j])
            self._P[w] = lo + j
        else:
            c = o
            self._P[w] = -1
        self._C[w] = c; self._C[w + RING] = c
        self._n = k + 1
        if (k + 1) % EVERY == 0:
            self._commit(k, T)

    def _commit(self, k: int, T: float) -> None:
        """Trace back the best chain ending in the last period; commit the beats heard at least LAG_S ago."""
        cut = k + 1 - int(round(LAG_S * FPS))
        if cut <= self._bound:
            return
        a = max(0, k - int(round(T)))
        s = a % RING
        b = a + int(np.argmax(self._C[s:s + (k - a + 1)]))
        m = 0
        while b >= self._bound and b >= 0 and k - b < RING:
            if b < cut:
                self._chain[m] = b
                m += 1
            b = int(self._P[b % RING])
        for i in range(m - 1, -1, -1):
            b = int(self._chain[i])
            if self._last_beat_tick < 0 or b - self._last_beat_tick >= MIN_GAP_R * self._T[b % RING]:
                if self._q_n < QUEUE:
                    self._q[(self._q_r + self._q_n) % QUEUE] = self._tt[b % RING]
                    self._q_n += 1
                self._last_beat_tick = b
        self._bound = cut
        # keep the scores small: only differences matter
        top = float(self._C[k % RING])
        self._C -= top

    # ------------------------------------------------------------------ production's own beat count

    def update_structural_novelty(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().update_structural_novelty(current_time, dt, fps_ratio)
        if self.novelty_detector.is_song_change:
            self._prod_count = 0

    def _run_tempo_and_phase_sweep(self, dt: float, is_strong_peak: bool) -> None:
        """Production's tempo sweep reads production's own beat count (its lock test), not the planned beats."""
        count = self.beat_count
        self.beat_count = self._prod_count
        super()._run_tempo_and_phase_sweep(dt, is_strong_peak)
        self.beat_count = count

    # ------------------------------------------------------------------ speaker time

    def _advance_speaker_flywheel(self, current_time: float, dt: float) -> None:
        count = self.beat_count
        self.beat_count = self._prod_count
        super()._advance_speaker_flywheel(current_time, dt)        # production's flywheel, unchanged inside
        self._prod_count = self.beat_count
        self.beat_count = count                                    # beat_count counts the planned beats only
        self._plan(current_time)
        net_delay = self.lookahead_seconds - getattr(self.ingestion, 'dynamic_audio_latency', 0.0) - self.hardware_latency
        speaker_now = current_time - net_delay
        fired = False
        while self._q_n > 0 and self._q[self._q_r] <= speaker_now + 1e-9:
            self._last_fired = float(self._q[self._q_r])
            self._q_r = (self._q_r + 1) % QUEUE
            self._q_n -= 1
            fired = True
        self.is_beat = fired
        if fired:
            self.beat_count += 1
            self._validate_beat()
        else:
            self.is_real_beat = self.is_dropped_beat = False
        # phase: 0 at the beat played last, 1 at the next committed one
        if self._last_fired is not None:
            nxt = float(self._q[self._q_r]) if self._q_n > 0 else self._last_fired + self._T[(self._n - 1) % RING] / FPS
            span = max(1e-3, nxt - self._last_fired)
            self._plan_phase = min(0.999, max(0.0, (speaker_now - self._last_fired) / span))
            self._plan_bpm = 60.0 / span

    def _validate_beat(self) -> None:
        """Production's test of a beat (onsets present around it) and its tag, at the planned beat."""
        speaker_offset = int(self.lookahead_seconds * self.odf_fps)
        speaker_center = max(0, min(self.odf_buffer_size - 1, (self.odf_buffer_size - 1) - speaker_offset))
        w_start = max(0, speaker_center - 6)
        w_end = min(self.odf_buffer_size, speaker_center + 7)
        local_energy = float(np.max(self.odf_buffer[w_start:w_end]))
        real = (local_energy > (self.config.real_beat_baseline_ratio * self.rolling_flux_baseline)
                and local_energy >= self.config.real_beat_energy_floor)
        self.is_real_beat, self.is_dropped_beat = real, not real
        if self.nb_bands >= 8:
            b_val = m_val = h_val = 0.0
            for k in range(w_start, w_end):
                flux = self.band_flux_buffer[(self.band_flux_write_idx + k) % self.odf_buffer_size]
                for b in self.kick_bands:
                    if b < len(flux): b_val += flux[b]
                for b in self.snare_mid_bands:
                    if b < len(flux): m_val += flux[b]
                for b in self.hat_bands:
                    if b < len(flux): h_val += flux[b]
            self.current_beat_tag = "Bass/Kick" if (b_val >= m_val and b_val >= h_val) else ("Snare/Mid" if m_val >= h_val else "Hi-hat/Cymbal")

    # ------------------------------------------------------------------ what the rest reads

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        # bar_position counts the beats with the flywheel's phase and tempo: hand it the planned ones
        bp = self._bar_position
        if not getattr(bp, "_lb_wrapped", False):
            orig = bp.update

            def update_from(analyzer: Any, now: float, dt_: float, _orig=orig) -> None:
                _orig(now, dt_, analyzer.dE, analyzer.ingestion.multiband_fft_values, analyzer.is_beat,
                      analyzer.beat_phase, analyzer._plan_bpm if analyzer._last_fired is not None else analyzer.bpm,
                      analyzer.signals)
            bp.update_from = update_from
            bp._lb_wrapped = True
        super().detect_band_peaks(current_time, dt, fps_ratio)

    @property
    def beat_phase(self) -> float:
        return float(self._plan_phase) if self._last_fired is not None else float(self.speaker_phase)

    @property
    def standalone_phase(self) -> float:
        return self.beat_phase
