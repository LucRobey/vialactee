"""
research/experiments/models/BarPositionAudioAnalyzer.py - Candidate of the music lab: the `bar_position` slot.

Run research/scoreboard/runs/2026-12-04_bar_position (work list M09). Production model plus `bar_position`: where the
latest beat sits in a bar of four, 1 being the first beat of the bar. Production's beats (`is_beat`) are not changed;
they are counted.

    bar_position    1 to 4: position in the bar of the latest beat. 0 once the music plays but before the first
                    beat; None until the first audio has reached the speakers. Assumes four beats to the bar.

How (the mathematics, with the worked moment, is in the run's FINDINGS.md):
- When the audio arrives, each tick stores three onset levels in dB from the rise of the bands (the analyzer's dE):
  low = bands 0-3, mid = bands 8-19 (the snare region), high = bands 20-31; and the running sum of the log level of
  bands 4-25, to get the mean spectrum over any stretch.
- At each beat (speaker time), the features of that beat: low, mid, high = their largest value within 3 ticks either
  side; chg = how much the shape of the spectrum differs between the beat interval after the beat and the one before.
  Each is turned into "how unusual" (z: minus its running mean, over its running spread, both over about 64 beats).
- Evidence for each position: B = z_mid + 0.5 z_high (the snare: beats 2 and 4), C = 0.4 z_chg (a new chord: beat 1,
  not beat 3), L = 0.3 z_low (the kick: beat 1). e = (-B + C + L, B, -B - C, B), each clipped to +-3.
- A four-state tracker (log scores S): at each beat, the position moves on by one (by none when the beat came after
  under 0.7 of the usual interval, by two after over 1.6), with a 1% chance of jumping anywhere; then S += e.
- Looking ahead: the beats the flywheel predicts within the 5 s already heard add half their evidence, each shifted
  by its distance in beats. Position = the best of S + look-ahead.
- The position switches EARLY_TICKS ticks before the flywheel's beat (production's beats are about 20 ms early or
  late against the truth's; switching slightly early keeps the latest beat's number right at the truth's beat).

Real-time (AXIOM-02): fixed-size rings and vectors created in __init__, updated in place; scalar maths per tick, a few
small vector operations per beat.
"""
from __future__ import annotations

import math

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

FPS: float = 60.0
LOW, MID, HIGH = (0, 4), (8, 20), (20, 32)     # bands summed for the three onset levels
SPEC = (4, 26)                                  # bands whose spectrum shape is compared across the beat
W_MID, W_HIGH, W_CHG, W_LOW = 1.0, 0.5, 0.4, 0.3
CLIP: float = 3.0           # one beat says at most this much
CAP_S: float = 12.0         # scores more than this under the best are held there (keeps the tracker able to turn)
EPS: float = 0.01           # chance per beat that the count jumped (a slip of our beats, an odd bar)
Z_TAU: float = 64.0         # running mean and spread over about this many beats
INSERT_R, SKIP_R = 0.7, 1.6  # a beat this much closer or farther than usual moves the count by 0 or 2
W_AHEAD: float = 0.5        # weight of each predicted beat ahead
EARLY_TICKS: int = 3        # switch to the new position this many ticks before the beat
NEAR: int = 3               # onset levels: largest within this many ticks either side
N_GAPS: int = 8             # the usual beat interval: median of the last 8 gaps
RESET_S: float = 2.5        # no beat for this long: the count starts again


class _RunZ:
    """Running mean and spread of a value, forgetting with a time constant of Z_TAU beats."""

    __slots__ = ("m", "v", "n")

    def __init__(self) -> None:
        self.m, self.v, self.n = 0.0, 1.0, 0

    def push(self, x: float) -> None:
        self.n += 1
        a = max(1.0 / Z_TAU, 1.0 / self.n)
        d = x - self.m
        self.m += a * d
        self.v = (1.0 - a) * (self.v + a * d * d)

    def z(self, x: float) -> float:
        return (x - self.m) / (math.sqrt(self.v) + 1e-6) if self.n > 3 else 0.0


def _db(x: float) -> float:
    return 10.0 * math.log10(max(x, 0.0) + 1e-6)


class BarPositionAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model plus the `bar_position` slot."""

    def __init__(self, infos, *args, **kwargs):
        super().__init__(infos, *args, **kwargs)
        cap = int((self.lookahead_seconds + 3.0) * FPS * 1.5) + 120
        nspec = SPEC[1] - SPEC[0]
        self._bp_cap = cap
        self._bp_t = np.zeros(cap, dtype=np.float64)
        self._bp_low = np.zeros(cap, dtype=np.float64)
        self._bp_mid = np.zeros(cap, dtype=np.float64)
        self._bp_high = np.zeros(cap, dtype=np.float64)
        self._bp_cum = np.zeros((cap, nspec), dtype=np.float64)     # running sum of the log spectrum, entry by entry
        self._bp_run = np.zeros(nspec, dtype=np.float64)
        self._bp_lev = np.zeros(nspec, dtype=np.float64)
        self._bp_x0 = np.zeros(nspec, dtype=np.float64)
        self._bp_x1 = np.zeros(nspec, dtype=np.float64)
        self._bp_gaps = np.zeros(N_GAPS, dtype=np.float64)
        self._bp_sorted = np.zeros(N_GAPS, dtype=np.float64)
        self._bp_S = np.zeros(4, dtype=np.float64)
        self._bp_tmp = np.zeros(4, dtype=np.float64)
        self._bp_e = np.zeros(4, dtype=np.float64)
        self._bp_look = np.zeros(4, dtype=np.float64)
        self._bp_feat = np.zeros(4, dtype=np.float64)              # low, mid, high, chg of one beat
        self._bp_reset()

    def _bp_reset(self) -> None:
        self._bp_n = 0                      # entries written (absolute count)
        self._bp_t0 = 0.0                   # arrival time of the first entry
        self._bp_t.fill(0.0)
        self._bp_run.fill(0.0)
        self._bp_z = [_RunZ() for _ in range(4)]
        self._bp_new_count()

    def _bp_new_count(self) -> None:
        self._bp_S.fill(0.0)
        self._bp_ngaps = 0
        self._bp_last = None                # speaker time of the latest beat counted
        self._bp_pos = 0
        self._bp_pre = False                # the coming beat was already counted, EARLY_TICKS ahead

    # ------------------------------------------------------------------ arrival time

    def _bp_store(self, now: float) -> None:
        dE = self.dE
        w = self._bp_n % self._bp_cap
        self._bp_low[w] = _db(float(dE[LOW[0]:LOW[1]].sum()))
        self._bp_mid[w] = _db(float(dE[MID[0]:MID[1]].sum()))
        self._bp_high[w] = _db(float(dE[HIGH[0]:HIGH[1]].sum()))
        lev = self.ingestion.multiband_fft_values
        buf = self._bp_lev
        np.add(lev[SPEC[0]:SPEC[1]], 1e-4, out=buf)
        np.log(buf, out=buf)
        np.add(self._bp_run, buf, out=self._bp_run)
        self._bp_cum[w] = self._bp_run
        self._bp_t[w] = now
        if self._bp_n == 0:
            self._bp_t0 = now
        self._bp_n += 1

    # ------------------------------------------------------------------ the features of one beat

    def _bp_features(self, a: int, h: int) -> bool:
        """Features of the beat at entry a (absolute index) with beat interval h ticks, into self._bp_feat.
        False when the entries it needs are not all in the ring."""
        n, cap = self._bp_n, self._bp_cap
        if a - h - 1 < max(0, n - cap) or a + h > n - 1:
            return False
        lo = hi = mi = -1e9
        for j in range(a - NEAR, min(n, a + NEAR + 1)):
            k = j % cap
            lo = max(lo, self._bp_low[k]); mi = max(mi, self._bp_mid[k]); hi = max(hi, self._bp_high[k])
        x0, x1, C = self._bp_x0, self._bp_x1, self._bp_cum
        np.subtract(C[(a - 1) % cap], C[(a - h - 1) % cap], out=x0)       # sum over [a - h, a)
        np.subtract(C[(a + h - 1) % cap], C[(a - 1) % cap], out=x1)       # sum over [a, a + h)
        x0 /= h
        x1 /= h
        x1 -= x0
        x1 -= x1.mean()
        self._bp_feat[0], self._bp_feat[1], self._bp_feat[2] = lo, mi, hi
        self._bp_feat[3] = math.sqrt(float(np.dot(x1, x1)))
        return True

    def _bp_evidence(self) -> None:
        """Evidence for positions 1..4 of the features in self._bp_feat, into self._bp_e."""
        z = self._bp_z
        f = self._bp_feat
        back = W_MID * z[1].z(f[1]) + W_HIGH * z[2].z(f[2])
        chg = W_CHG * z[3].z(f[3])
        low = W_LOW * z[0].z(f[0])
        e = self._bp_e
        e[0], e[1], e[2], e[3] = -back + chg + low, back, -back - chg, back
        np.clip(e, -CLIP, CLIP, out=e)

    # ------------------------------------------------------------------ one beat counted

    def _bp_speaker_entry(self, now: float) -> int:
        """Absolute index of the entry reaching the speakers now."""
        target = now - self.lookahead_seconds + 0.5 / FPS
        n, cap = self._bp_n, self._bp_cap
        low = max(0, n - cap)
        i = max(low, min(n - 1, n - 1 - int(self.lookahead_seconds * FPS) + 5))    # where it is at 60 ticks a second
        while i > low and self._bp_t[i % cap] > target:
            i -= 1
        while i + 1 < n and self._bp_t[(i + 1) % cap] <= target:
            i += 1
        return i

    def _bp_beat(self, now: float, ahead_s: float) -> None:
        """Count the beat that reaches the speakers ahead_s from now."""
        t_beat = now + ahead_s
        if self._bp_last is not None and t_beat - self._bp_last > RESET_S:
            self._bp_new_count()
        gap = None if self._bp_last is None else (t_beat - self._bp_last) * FPS
        if gap is not None:
            self._bp_gaps[self._bp_ngaps % N_GAPS] = gap
            self._bp_ngaps += 1
        m = min(self._bp_ngaps, N_GAPS)
        if m > 0:
            srt = self._bp_sorted[:m]
            np.copyto(srt, self._bp_gaps[:m])
            srt.sort()
            ibi = 0.5 * (srt[(m - 1) // 2] + srt[m // 2])
        else:
            ibi = 30.0
        ibi = min(60.0, max(12.0, ibi))
        h = int(ibi)
        S = self._bp_S
        if gap is not None:
            r = gap / ibi
            step = 0 if r < INSERT_R else (2 if r > SKIP_R else 1)
            total = float(np.logaddexp.reduce(S))
            tmp = self._bp_tmp
            for p in range(4):
                tmp[p] = S[(p - step) % 4]
            np.add(tmp, math.log(1.0 - EPS), out=tmp)
            np.logaddexp(tmp, math.log(EPS / 3.0) + total, out=S)
            S -= S.max()
        a = self._bp_speaker_entry(now) + int(round(ahead_s * FPS))
        if self._bp_features(a, h):
            for i in range(4):
                self._bp_z[i].push(float(self._bp_feat[i]))
            self._bp_evidence()
            S += self._bp_e
            np.maximum(S, S.max() - CAP_S, out=S)
        look = self._bp_look
        look.fill(0.0)
        K = int((self.lookahead_seconds * FPS - 2 * ibi) // ibi)
        for k in range(1, K + 1):
            if not self._bp_features(int(round(a + k * ibi)), h):
                break
            self._bp_evidence()
            for p in range(4):
                look[p] += W_AHEAD * self._bp_e[(p + k) % 4]
        np.add(S, look, out=look)
        self._bp_pos = int(np.argmax(look)) + 1
        self._bp_last = t_beat

    # ------------------------------------------------------------------ per tick

    def detect_band_peaks(self, current_time, dt, fps_ratio):
        super().detect_band_peaks(current_time, dt, fps_ratio)   # everything production does, unchanged
        self._bp_store(current_time)
        if current_time - self._bp_t0 < self.lookahead_seconds:
            return                                                # the music has not reached the speakers: None
        rate = max(1.0, float(self.bpm)) / 60.0                   # flywheel beats a second
        if self.is_beat:
            if self._bp_pre:
                self._bp_pre = False                              # counted EARLY_TICKS ahead already
            else:
                self._bp_beat(current_time, 0.0)
        elif self._bp_pre:
            if self.speaker_phase < 0.5:                          # the phase wrapped without a beat
                self._bp_pre = False
        elif self.speaker_phase > 0.5 and self.speaker_phase + EARLY_TICKS * rate * dt >= 1.0:
            self._bp_beat(current_time, (1.0 - self.speaker_phase) / rate)
            self._bp_pre = True
        self.signals.bar_position = self._bp_pos
