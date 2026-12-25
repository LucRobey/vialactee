"""
music/BeatPlanner.py - The beats of the main analyzer, planned on the onsets while the audio arrives.

Promoted from the music lab on 2026-12-04 with the owner's approval (research/scoreboard/runs/2026-12-04_beat_lookahead,
work list M18; the owner: "the most important thing is the beat. So if we have a better beat now, we promote it").
Used by MultiBandOnsetAudioAnalyzer (the main analyzer), which calls `play()` once per tick right after its phase
flywheel. Until then a beat was each wrap of that flywheel, steered by a 5 s window weighted toward the newest audio,
which is 5 s after what the speakers play.

    is_beat       a planned beat reaches the speakers on this tick (copied by the Listener into `beat`)
    beat_count    counts the planned beats; the flywheel keeps its own count for its lock test (`_fly_count`)
    beat_phase    0 at the beat played last, 1 at the next planned one (known in advance: anticipation)

How (the mathematics, with a worked moment, is in the run's FINDINGS.md):
- Onset o[k]: the rise of the 32 bands summed (the analyzer's dE), over its running root-mean-square (about 4 s).
- Period T (ticks): the flywheel's tempo, unless another period makes the onsets of the last 10 s at least 1.2 times
  more regular (mean autocorrelation at 1 to 4 periods) and is not that tempo, its double or its half; then that
  period, at the octave nearest the flywheel's. Checked every half second.
- Planner: C[k] = o[k] + max over p in [k - 2T, k - T/2] of (C[p] - ALPHA log((k - p) / T)^2). Every half second the
  best chain ending in the last period is traced back; its beats heard at least LAG_S ago are committed.
- A committed beat fires when the speakers reach it (the flywheel's delay, latency compensation included), and is
  tested and tagged with the flywheel's own rule (onsets present around it; kick, snare or hat).
- Doubled slow songs (since 2026-12-09, run 2026-12-09_slow_beats, work list M20, owner approved): while the tempo
  judge (music/TempoOctaveJudge.py) has said "half" over more than HALF_SHARE of the last HALF_TAU_S, and the beats run
  at HALF_MIN_BPM or faster, only every other beat of the chain is committed: the half (by the order of the beats)
  whose running mean of log high-band rise (bands HIGH_LO..31, hats and snares) plus log low-band rise (bands
  0..LOW_N-1, kick), over about PARITY_TAU beats, is the larger. The phase and tempo handed on then follow the beats
  played. The kick was added the same day (run 2026-12-09_beat_misses, work list M29, owner approved): on hats alone
  Come Together's two halves are nearly tied and the choice flipped to the "and".

Scores (run 2026-12-04_beat_lookahead): `beat` 76.4 -> 90.3 on the open tracks, 85.0 -> 90.7 on the check tracks; every
one of the 20 songs better or equal. `bar_position` (which counts these beats) 49.8 -> 57.7 open, 65.9 -> 62.0 check; then 65.3 open, 71.5 check
once it counted doubled beats in eights (music/BarPositionSignal.py, 2026-12-05).
Cost on the PC: +0.14 ms per listener step, mostly the tempo check. Raspberry Pi cost not measured.
Doubled slow songs (run 2026-12-09_slow_beats): `beat` 90.3 -> 93.6 open, 90.7 -> 94.9 check (Sucker for Pain 66 -> 98,
Where Is My Mind 65 -> 93, Hotel California 71 -> 87, Come Together 71 -> 83; Piece of My Heart, a really fast song the
judge halves too, 90 -> 78); `bar_position` 65.3 -> 68.0 open, 71.5 -> 71.9 check.
Hats and kick (run 2026-12-09_beat_misses): `beat` 93.6 -> 94.5 open, all of it Come Together (83 -> 92); 94.9 -> 94.9
check.

Real-time (AXIOM-02): every array is created in __init__ and updated in place.
"""
from __future__ import annotations

import math
from typing import Any, Optional, Tuple

import numpy as np

FPS: float = 60.0
NORM_S: float = 4.0            # running spread of the onset stream over about this long
ALPHA: float = 100.0           # how much a beat interval that differs from the period costs (log-ratio squared)
LO_R, HI_R = 0.5, 2.0          # a beat looks for the previous one between 0.5 and 2 periods back
LAG_S: float = 3.0             # a beat is committed once this much audio after it has been heard (at most the
                               # look-ahead minus 1 s, so it is committed before the speakers reach it)
EVERY: int = 30                # ticks between two commits, and between two tempo checks
MIN_GAP_R: float = 0.4         # two committed beats are at least 0.4 period apart
TEMPO_WIN_S: float = 10.0      # the tempo check looks at the onsets of the last 10 s
TEMPO_RATIO: float = 1.2       # another period must be this much more regular than the flywheel's
TEMPO_START: int = 300         # first tempo check after this many ticks
HARM: int = 4                  # comb: autocorrelation at 1..4 periods
OCTAVE_TOL: float = 0.06       # within this many octaves of an octave of the flywheel's tempo: the same tempo
BPM_LO, BPM_HI = 40.0, 240.0   # the flywheel's tempo is read within these bounds
T_MIN, T_MAX = 15.0, 90.0      # beat period bounds, in ticks
GRID_BPM = np.arange(60.0, 200.5, 1.0)
RING: int = 1024               # ticks kept (tempo window 600, planner window under 400)
QUEUE: int = 256               # committed beats waiting for the speakers
HALF_TAU_S: float = 15.0       # doubled slow songs: the judge's "half" averaged over about this long...
HALF_SHARE: float = 0.5        # ...must hold more than this share of it,
HALF_MIN_BPM: float = 140.0    # and the beats run at least this fast (the judge's own bound)
HIGH_LO: int = 20              # bands HIGH_LO..31 (hats, snares)...
LOW_N: int = 4                 # ...and bands 0..LOW_N-1 (kick) tell which half of the beats is the right one
HIGH_NEAR: int = 3             # a beat's rise in those bands: the largest within this many ticks either side
PARITY_TAU: float = 16.0       # running mean over about this many beats of each half


def next_beat_in(analyzer: Any) -> Optional[float]:
    """Seconds until a light for the next beat must leave, None when no beat is coming."""
    planner = getattr(analyzer, "_beats", None)
    if planner is not None and planner.enabled:
        return planner.next_in
    return (1.0 - float(analyzer.beat_phase)) * 60.0 / max(1.0, float(analyzer.bpm))


class BeatPlanner:
    """Plans the beats at arrival time and plays them at speaker time. Live sound: music/LiveBeatPlanner.py."""

    every: int = EVERY                          # ticks between two commits
    half_tau_s: float = HALF_TAU_S

    def __init__(self, enabled: bool = True) -> None:
        self.enabled: bool = enabled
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
        self._grid_T = 60.0 * FPS / GRID_BPM
        L = self._grid_T[:, None] * np.arange(1, HARM + 1)[None, :]
        self._g0 = np.floor(L).astype(np.int64)
        self._g1 = self._g0 + 1
        self._gf = L - self._g0
        self._gs = np.zeros(len(self._grid_T))
        self._ga = np.zeros(self._g0.shape)
        self._gb = np.zeros(self._g0.shape)
        self._chain = np.zeros(RING, dtype=np.int64)
        self._q = np.zeros(QUEUE)
        self._hi = np.zeros(RING)               # high-band rise of each tick
        self._lo = np.zeros(RING)               # low-band rise of each tick
        self._H = np.zeros(RING)                # running share of the judge's "half" at each tick
        self._M = np.zeros(2)                   # running mean of log high + log low rise of each half of the beats
        self._Mn = np.zeros(2, dtype=np.int64)
        self.reset()

    def reset(self) -> None:
        self._n = 0
        self._m = self._var = 0.0
        self._o.fill(0.0); self._C.fill(0.0); self._P.fill(-1); self._T.fill(0.0); self._tt.fill(0.0)
        self._own_T: Optional[float] = None
        self._forced_T: Optional[float] = None     # a period given by hand (the Tap key, live sound only)
        self._bound = 0
        self._lag = int(round(LAG_S * FPS))
        self._last_beat_tick = -1
        self._q_r = self._q_n = 0
        self._last_fired: Optional[float] = None   # speaker-clock time of the latest beat played
        self.phase = 0.0
        self.bpm = 120.0
        self.next_in: Optional[float] = None       # seconds until a light for the next beat must leave
        self._hi.fill(0.0); self._lo.fill(0.0); self._H.fill(0.0); self._M.fill(0.0); self._Mn.fill(0)
        self._h = 0.0                              # running share of the judge's "half"
        self._parity = 0                           # beats of the chain committed so far (played or not)

    @property
    def playing(self) -> bool:
        """A planned beat has reached the speakers: the phase and tempo below are the planned ones."""
        return self.enabled and self._last_fired is not None

    def phase_and_bpm(self, analyzer: Any) -> Tuple[float, float]:
        """The phase and tempo of the beats that are played (the flywheel's until the first planned beat)."""
        return (self.phase, self.bpm) if self.playing else (float(analyzer.speaker_phase), float(analyzer.bpm))

    # ------------------------------------------------------------------ arrival time

    def _tempo_check(self, k: int, Tp: float) -> None:
        """Replace the flywheel's period when the onsets are clearly more regular at another one (not an octave)."""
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

    def _plan(self, now: float, rises: Any, bpm: float, half: bool = False) -> None:
        """One arrival tick of the planner. `half`: the tempo judge says the beats run at double speed."""
        k = self._n
        w = k % RING
        x = float(np.sum(rises))
        self._hi[w] = float(np.sum(rises[HIGH_LO:]))
        self._lo[w] = float(np.sum(rises[:LOW_N]))
        self._h += ((1.0 if half else 0.0) - self._h) / (self.half_tau_s * FPS)
        self._H[w] = self._h
        a = 1.0 / (NORM_S * FPS)
        self._m += a * (x - self._m)
        self._var += a * (x * x - self._var)
        o = x / (math.sqrt(max(self._var, 1e-12)) + 1e-9)
        self._o[w] = o; self._o[w + RING] = o
        self._tt[w] = now
        Tp = 60.0 * FPS / min(BPM_HI, max(BPM_LO, float(bpm)))
        if k % EVERY == 0 and k >= TEMPO_START:
            self._tempo_check(k, Tp)
        T = self._forced_T or self._own_T or Tp
        T = min(T_MAX, max(T_MIN, T))
        self._T[w] = T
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
        if (k + 1) % self.every == 0:
            self._commit(k, T)

    def _commit(self, k: int, T: float) -> None:
        """Trace back the best chain ending in the last period; commit the beats heard at least LAG_S ago (less when
        the look-ahead is short: a beat must be committed a second before the speakers reach it)."""
        cut = k + 1 - self._lag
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
            Tb = float(self._T[b % RING])
            if self._last_beat_tick < 0 or b - self._last_beat_tick >= MIN_GAP_R * Tb:
                self._last_beat_tick = b
                if not self._played_half(b, Tb):
                    continue
                if self._q_n < QUEUE:
                    self._q[(self._q_r + self._q_n) % QUEUE] = self._tt[b % RING]
                    self._q_n += 1
        self._bound = cut
        self._C -= float(self._C[k % RING])       # keep the scores small: only differences matter

    def _played_half(self, b: int, Tb: float) -> bool:
        """Every beat of the chain passes here once, in order. False when the song is judged doubled and beat b is in
        the half of the beats with less high-band times low-band rise (hats and snares, kick)."""
        j = self._parity % 2
        self._parity += 1
        f = self._rise_at(b)
        self._Mn[j] += 1
        self._M[j] = f if self._Mn[j] == 1 else self._M[j] + (f - self._M[j]) / PARITY_TAU
        if not (self._H[b % RING] > HALF_SHARE and 60.0 * FPS / max(Tb, 1e-6) >= HALF_MIN_BPM
                and self._Mn[0] > 0 and self._Mn[1] > 0):
            return True
        return j == (0 if self._M[0] >= self._M[1] else 1)

    def _rise_at(self, b: int) -> float:
        """Log high-band rise (hats, snares) plus log low-band rise (kick) at beat b."""
        hi = lo = 0.0
        for t in range(max(0, b - HIGH_NEAR, self._n - RING), min(self._n, b + HIGH_NEAR + 1)):
            hi = max(hi, float(self._hi[t % RING]))
            lo = max(lo, float(self._lo[t % RING]))
        return math.log10(hi + 1e-3) + math.log10(lo + 1e-3)

    # ------------------------------------------------------------------ speaker time

    def play(self, a: Any, now: float, count: int) -> None:
        """One tick, right after the analyzer's flywheel. `count`: the analyzer's beat_count before the flywheel."""
        if not self.enabled:
            return
        a.beat_count = count                       # the flywheel's beats are not the ones played
        self._lag = max(0, min(int(round(LAG_S * FPS)), int(a.lookahead_seconds * FPS) - 2 * EVERY))
        judge = getattr(a, "_octave", None)
        self._plan(now, a.dE, a.bpm, bool(judge is not None and judge.half))
        net_delay = a.lookahead_seconds - getattr(a.ingestion, 'dynamic_audio_latency', 0.0) - a.hardware_latency
        speaker_now = now - net_delay
        fired = False
        while self._q_n > 0 and self._q[self._q_r] <= speaker_now + 1e-9:
            self._last_fired = float(self._q[self._q_r])
            self._q_r = (self._q_r + 1) % QUEUE
            self._q_n -= 1
            fired = True
        a.is_beat = fired
        if fired:
            a.beat_count += 1
            self._validate(a, int(a.lookahead_seconds * a.odf_fps))
        else:
            a.is_real_beat = a.is_dropped_beat = False
        if self._last_fired is not None:
            nxt = float(self._q[self._q_r]) if self._q_n > 0 else self._last_fired + self._T[(self._n - 1) % RING] / FPS
            self.next_in = max(0.0, nxt - speaker_now)
            span = max(1e-3, nxt - self._last_fired)
            self.phase = min(0.999, max(0.0, (speaker_now - self._last_fired) / span))
            self.bpm = 60.0 / span

    @staticmethod
    def _validate(a: Any, ticks_ago: int) -> None:
        """The flywheel's test of a beat (onsets present around it) and its tag, at the beat heard `ticks_ago`."""
        speaker_center = max(0, min(a.odf_buffer_size - 1, (a.odf_buffer_size - 1) - ticks_ago))
        w_start = max(0, speaker_center - 6)
        w_end = min(a.odf_buffer_size, speaker_center + 7)
        local_energy = float(np.max(a.odf_buffer[w_start:w_end]))
        real = (local_energy > (a.config.real_beat_baseline_ratio * a.rolling_flux_baseline)
                and local_energy >= a.config.real_beat_energy_floor)
        a.is_real_beat, a.is_dropped_beat = real, not real
        if a.nb_bands >= 8:
            b_val = m_val = h_val = 0.0
            for k in range(w_start, w_end):
                flux = a.band_flux_buffer[(a.band_flux_write_idx + k) % a.odf_buffer_size]
                for b in a.kick_bands:
                    if b < len(flux): b_val += flux[b]
                for b in a.snare_mid_bands:
                    if b < len(flux): m_val += flux[b]
                for b in a.hat_bands:
                    if b < len(flux): h_val += flux[b]
            a.current_beat_tag = "Bass/Kick" if (b_val >= m_val and b_val >= h_val) else ("Snare/Mid" if m_val >= h_val else "Hi-hat/Cymbal")
