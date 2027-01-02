"""
music/BarPositionSignal.py - The truth-mirrored signal `bar_position`: where is the latest beat in its bar of four?

Promoted from the music lab on 2026-12-04 with the owner's approval (research/scoreboard/runs/2026-12-04_bar_position,
work list M09; the owner: "we don't have anything yet, we might as well have that"). Used by
MultiBandOnsetAudioAnalyzer (the main analyzer) and by every model built on it, which call `update_from()` once per
tick after the beat flywheel; nothing the analyzer already computes is changed. Until then nothing produced the slot.

    bar_position    1 to 4: position in the bar of the latest beat, 1 being the first beat of the bar. 0 once the
                    music plays but before the first beat; None until the first audio has reached the speakers.
                    Assumes four beats to the bar (also when music/BeatsPerBarSignal.py says 3). Production's own beats (`is_beat`)
                    are counted; where they run at double speed, each position is held over two of them.

How (the mathematics, with a worked moment, is in the run's FINDINGS.md):
- When the audio arrives, each tick stores three onset levels in dB from the rise of the bands (the analyzer's dE):
  low = bands 0-3, mid = bands 8-19 (the snare region), high = bands 20-31; and the running sum of the log level of
  bands 4-25, to get the mean spectrum over any stretch.
- At each beat (speaker time), the features of that beat: low, mid, high = their largest value within 3 ticks either
  side; chg = how much the shape of the spectrum differs between the beat interval after the beat and the one before.
  notes (since 2026-12-09) = how much the 12 notes (the front end's chroma, scaled to length 1 each tick) differ
  between the two beats after the beat and the two before; left out where those beats are not all heard.
  Each is turned into "how unusual" (z: minus its running mean, over its running spread, both over about 64 beats).
- Evidence for each position: B = 1.5 tanh(B0 / 1.5), B0 = z_mid + 0.5 z_high - max(0, z_low) (the snare: beats 2 and 4;
  since run 2026-12-22_bar_snare_without_low, work list M31, owner approved 2026-12-22, a strong low hit is taken off, so
  a kick with a bright sound on top is not a snare, and one loud hit is softly limited), C = 0.4 z_chg + 0.2 z_notes (a new
  chord: beat 1, not beat 3), L = 0.3 z_low (the kick: beat 1). e = (-B + C + L, B, -B - C, B), each clipped to +-3.
- A four-state tracker (log scores S): at each beat, the position moves on by one (by none when the beat came after
  under 0.7 of the usual interval, by two after over 1.6), with a 1% chance of jumping anywhere; then S += e.
- Waiting beats (run 2026-12-29_bar_position_live, work list M49, owner approved 2026-12-29): a beat is measured once the NOTE_BEATS
  intervals after it have been heard, and its evidence goes to position p + the positions counted since. With the 5 s look-ahead no
  beat waits. Before, with live sound (no look-ahead) no beat was ever measured and the answer stayed on 1.
- Live beats are sent early (2027-01-01, the owner: "let's fix them"): LiveBeatPlanner lights a beat before its sound is heard, by the age
  of the sound plus the delay of the lamps. The beat is measured that much later, where its drum is. Before, with the lamps' delay set
  (0.08 s), the sound just before the drum was measured and the count was often one beat off.
- Looking ahead: the beats the flywheel predicts within the look-ahead already heard add half their evidence, each
  shifted by its distance in beats. Position = the best of S + look-ahead + W_HABIT * H.
- The habit H (run 2026-12-22_bar_downbeat_memory, work list M30, owner approved 2026-12-22): the mean evidence of each
  position, fading over HABIT_BEATS beats and moved on with the count. S forgets anything older than a few beats, so the
  count changed its mind in passages with unclear drums; H reads no future audio.
- The position switches EARLY_TICKS ticks before the beat, at the tick it will play. Since 2026-12-04 the beats
  counted are the planned ones of music/BeatPlanner.py, with their phase and tempo (`BeatPlanner.phase_and_bpm`).
- Beats at double speed (run 2026-12-04_bar_on_planned_beats, work list M19, owner approved 2026-12-05): an
  eight-state tracker runs beside the four-state one on the same beats and evidence, state s meaning position
  s // 2 + 1, first or second of its two beats; the evidence goes on the even states only. It is shown while the tempo
  the analyzer reports (`effective_bpm`, halved by its tempo judge on slow songs) is 0.4 to 0.6 of the rate of the
  beats played: then four of our beats are only half a bar.

Scores (run 2026-12-04_bar_position): the right number on 49.8% of the checked truth beats of the open tracks and
65.9% of the check tracks (a random choice: 25%). On the planned beats with the eight-beat count (run
2026-12-04_bar_on_planned_beats): 65.3% open, 71.5% check (57.7% and 62.0% without it). With the
change of notes (run 2026-12-09_bar_profile, work list M28, owner approved 2026-12-09): 67.6% -> 71.1% open, 72.4% ->
81.7% check; the drums look the same on beats 1 and 3, the chords do not. With the habit: 72.8% open, 82.4% check.
With the low hit taken off the snare: 74.8% open, 85.3% check. With live sound, since the waiting beats: 74.1% open, 78.2% check (25% before). Raspberry Pi cost not measured.

Real-time (AXIOM-02): fixed-size rings and vectors created in __init__, updated in place; scalar maths per tick, a few
small vector operations per beat.
"""
from __future__ import annotations

import math
from typing import Any, Optional

import numpy as np

FPS: float = 60.0
LOW, MID, HIGH = (0, 4), (8, 20), (20, 32)     # bands summed for the three onset levels
SPEC = (4, 26)                                  # bands whose spectrum shape is compared across the beat
W_MID, W_HIGH, W_CHG, W_LOW = 1.0, 0.5, 0.4, 0.3
LOW_OFF: float = 1.0        # how much of an unusually strong low hit is taken off the snare
SNARE_LIMIT: float = 1.5    # the snare evidence of one beat never passes this
W_NOTES: float = 0.2        # weight of the change of notes
NOTE_BEATS: int = 2         # notes compared over this many beats before and after
CLIP: float = 3.0           # one beat says at most this much
CAP_S: float = 12.0         # scores more than this under the best are held there (keeps the tracker able to turn)
EPS: float = 0.01           # chance per beat that the count jumped (a slip of our beats, an odd bar)
Z_TAU: float = 64.0         # running mean and spread over about this many beats
INSERT_R, SKIP_R = 0.7, 1.6  # a beat this much closer or farther than usual moves the count by 0 or 2
W_AHEAD: float = 0.5        # weight of each predicted beat ahead
HABIT_BEATS: float = 64.0   # the habit fades with this time constant, in beats (16 bars)
W_HABIT: float = 8.0        # its weight: a habit of 1 counts as much as 8 of evidence
EARLY_TICKS: int = 3        # switch to the new position this many ticks before the beat
NEAR: int = 3               # onset levels: largest within this many ticks either side
N_GAPS: int = 8             # the usual beat interval: median of the last 8 gaps
WAITING: int = 6            # beats that may wait to be measured; an older one is given up
RESET_S: float = 2.5        # no beat for this long: the count starts again
HALF_LO, HALF_HI = 0.4, 0.6  # reported tempo (effective_bpm) / rate of the beats played in this band: beats doubled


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

    def clear(self) -> None:
        self.m, self.v, self.n = 0.0, 1.0, 0


def _db(x: float) -> float:
    return 10.0 * math.log10(max(x, 0.0) + 1e-6)


class BarPositionSignal:
    """Measures the band onsets at arrival time; counts the analyzer's beats at speaker time, in fours, or in eights
    (two beats per position) while `half` says the beats run at double speed."""

    def __init__(self, lookahead_seconds: float) -> None:
        self.lookahead_seconds: float = float(lookahead_seconds)
        cap = int((self.lookahead_seconds + 3.0) * FPS * 1.5) + 120
        nspec = SPEC[1] - SPEC[0]
        self._cap: int = cap
        self._t = np.zeros(cap, dtype=np.float64)          # arrival time of each entry
        self._low = np.zeros(cap, dtype=np.float64)
        self._mid = np.zeros(cap, dtype=np.float64)
        self._high = np.zeros(cap, dtype=np.float64)
        self._cum = np.zeros((cap, nspec), dtype=np.float64)    # running sum of the log spectrum, entry by entry
        self._run = np.zeros(nspec, dtype=np.float64)
        self._lev = np.zeros(nspec, dtype=np.float64)
        self._x0 = np.zeros(nspec, dtype=np.float64)
        self._x1 = np.zeros(nspec, dtype=np.float64)
        self._ncum = np.zeros((cap, 12), dtype=np.float64)  # running sum of the notes, entry by entry
        self._nrun = np.zeros(12, dtype=np.float64)
        self._n0 = np.zeros(12, dtype=np.float64)
        self._n1 = np.zeros(12, dtype=np.float64)
        self._gaps = np.zeros(N_GAPS, dtype=np.float64)
        self._sorted = np.zeros(N_GAPS, dtype=np.float64)
        self._S = np.zeros(4, dtype=np.float64)
        self._tmp = np.zeros(4, dtype=np.float64)
        self._e = np.zeros(4, dtype=np.float64)
        self._look = np.zeros(4, dtype=np.float64)
        self._S8 = np.zeros(8, dtype=np.float64)            # the eight-beat count (two of our beats per position)
        self._tmp8 = np.zeros(8, dtype=np.float64)
        self._look8 = np.zeros(8, dtype=np.float64)
        self._H = np.zeros(4, dtype=np.float64)             # the habit, for each count
        self._H8 = np.zeros(8, dtype=np.float64)
        self.half = False                                   # our beats run at double speed: show the eight-beat count
        self._feat = np.zeros(4, dtype=np.float64)          # low, mid, high, chg of one beat
        self._z = (_RunZ(), _RunZ(), _RunZ(), _RunZ())
        self._nz = _RunZ()
        self.reset()

    def reset(self) -> None:
        self._n = 0                 # entries written (absolute count)
        self._t0 = 0.0              # arrival time of the first entry
        self._t.fill(0.0)
        self._run.fill(0.0)
        self._nrun.fill(0.0)
        self._nz.clear()
        self._notes = -1.0          # change of notes of the beat measured last, -1 when not known
        for z in self._z:
            z.clear()
        self.counted, self.beat_entry, self.interval = 0, -1, 30      # read by music/BeatsPerBarSignal.py
        self.early_s = 0.0          # live sound: a beat is sent this long before its sound is heard
        self._new_count()

    def _new_count(self) -> None:
        self._S.fill(0.0)
        self._S8.fill(0.0)
        self._H.fill(0.0)
        self._H8.fill(0.0)
        self._ngaps = 0
        self._last = None           # speaker time of the latest beat counted
        self._pos = 0
        self._pre = False           # the coming beat was already counted, EARLY_TICKS ahead
        self._turn = 0              # positions moved on since the count started
        self._waiting: list = []    # beats not measured yet: (entry, interval, turn)

    # ------------------------------------------------------------------ arrival time

    def _store(self, now: float, rises: Any, levels: Any, notes: Optional[Any]) -> None:
        w = self._n % self._cap
        self._low[w] = _db(float(rises[LOW[0]:LOW[1]].sum()))
        self._mid[w] = _db(float(rises[MID[0]:MID[1]].sum()))
        self._high[w] = _db(float(rises[HIGH[0]:HIGH[1]].sum()))
        buf = self._lev
        np.add(levels[SPEC[0]:SPEC[1]], 1e-4, out=buf)
        np.log(buf, out=buf)
        np.add(self._run, buf, out=self._run)
        self._cum[w] = self._run
        if notes is not None:
            x = self._n0
            np.copyto(x, notes)
            x /= math.sqrt(float(np.dot(x, x))) + 1e-9
            np.add(self._nrun, x, out=self._nrun)
        self._ncum[w] = self._nrun
        self._t[w] = now
        if self._n == 0:
            self._t0 = now
        self._n += 1

    # ------------------------------------------------------------------ the features of one beat

    def _features(self, a: int, h: int) -> bool:
        """Features of the beat at entry a (absolute index) with beat interval h ticks, into self._feat.
        False when the entries it needs are not all in the ring."""
        n, cap = self._n, self._cap
        if a - h - 1 < max(0, n - cap) or a + h > n - 1:
            return False
        lo = hi = mi = -1e9
        for j in range(a - NEAR, min(n, a + NEAR + 1)):
            k = j % cap
            lo = max(lo, self._low[k]); mi = max(mi, self._mid[k]); hi = max(hi, self._high[k])
        x0, x1, C = self._x0, self._x1, self._cum
        np.subtract(C[(a - 1) % cap], C[(a - h - 1) % cap], out=x0)       # sum over [a - h, a)
        np.subtract(C[(a + h - 1) % cap], C[(a - 1) % cap], out=x1)       # sum over [a, a + h)
        x0 /= h
        x1 /= h
        x1 -= x0
        x1 -= x1.mean()
        self._feat[0], self._feat[1], self._feat[2] = lo, mi, hi
        self._feat[3] = math.sqrt(float(np.dot(x1, x1)))
        self._notes = -1.0
        w = NOTE_BEATS * h
        if a - w - 1 >= max(0, n - cap) and a + w - 1 <= n - 1:
            x0, x1, C = self._n0, self._n1, self._ncum
            np.subtract(C[(a - 1) % cap], C[(a - w - 1) % cap], out=x0)   # sum over [a - w, a)
            np.subtract(C[(a + w - 1) % cap], C[(a - 1) % cap], out=x1)   # sum over [a, a + w)
            x1 -= x0
            x1 /= w
            self._notes = math.sqrt(float(np.dot(x1, x1)))
        return True

    def accents(self, entry: int) -> Optional[tuple]:
        """The five accents of the beat at `entry`: low, mid, high onset, change of the spectrum, change of the notes (negative when
        unknown). None when the sound around it is not all in memory."""
        return (self._feat[0], self._feat[1], self._feat[2], self._feat[3], self._notes) if self._features(entry, self.interval) else None

    def _evidence(self) -> None:
        """Evidence for positions 1..4 of the features in self._feat, into self._e."""
        z, f, e = self._z, self._feat, self._e
        z_low = z[0].z(f[0])
        back = W_MID * z[1].z(f[1]) + W_HIGH * z[2].z(f[2]) - LOW_OFF * max(0.0, z_low)
        back = SNARE_LIMIT * math.tanh(back / SNARE_LIMIT)
        chg = W_CHG * z[3].z(f[3])
        if self._notes >= 0.0:
            chg += W_NOTES * self._nz.z(self._notes)
        low = W_LOW * z_low
        e[0], e[1], e[2], e[3] = -back + chg + low, back, -back - chg, back
        np.clip(e, -CLIP, CLIP, out=e)

    # ------------------------------------------------------------------ one beat counted

    def _speaker_entry(self, now: float) -> int:
        """Absolute index of the entry reaching the speakers now."""
        target = now - self.lookahead_seconds + 0.5 / FPS
        n, cap = self._n, self._cap
        low = max(0, n - cap)
        i = max(low, min(n - 1, n - 1 - int(self.lookahead_seconds * FPS) + 5))    # where it is at 60 ticks a second
        while i > low and self._t[i % cap] > target:
            i -= 1
        while i + 1 < n and self._t[(i + 1) % cap] <= target:
            i += 1
        return i

    def _measure(self, entry: int, h: int, turn: int) -> None:
        """Add the evidence of the beat at `entry`, counted when the turn was `turn`."""
        if not self._features(entry, h):
            return
        for i in range(4):
            self._z[i].push(float(self._feat[i]))
        if self._notes >= 0.0:
            self._nz.push(self._notes)
        self._evidence()
        S, S8, moved = self._S, self._S8, self._turn - turn
        for p in range(4):
            e, q, q8 = float(self._e[p]), (p + moved) % 4, (2 * p + moved) % 8      # eights: evidence on the true beats only
            S[q] += e
            S8[q8] += e
            self._H[q] += e / HABIT_BEATS
            self._H8[q8] += e / HABIT_BEATS
        np.maximum(S, S.max() - CAP_S, out=S)
        np.maximum(S8, S8.max() - CAP_S, out=S8)

    def _beat(self, now: float, ahead_s: float) -> None:
        """Count the beat that reaches the speakers ahead_s from now. Its sound is heard `early_s` after that."""
        t_beat = now + ahead_s
        if self._last is not None and t_beat - self._last > RESET_S:
            self._new_count()
        gap = None if self._last is None else (t_beat - self._last) * FPS
        if gap is not None:
            self._gaps[self._ngaps % N_GAPS] = gap
            self._ngaps += 1
        m = min(self._ngaps, N_GAPS)
        if m > 0:
            srt = self._sorted[:m]
            np.copyto(srt, self._gaps[:m])
            srt.sort()
            ibi = 0.5 * (srt[(m - 1) // 2] + srt[m // 2])
        else:
            ibi = 30.0
        ibi = min(60.0, max(12.0, ibi))
        h = int(ibi)
        S, S8 = self._S, self._S8
        if gap is not None:
            r = gap / ibi
            step = 0 if r < INSERT_R else (2 if r > SKIP_R else 1)
            self._move(S, self._tmp, step)
            self._move(S8, self._tmp8, step)
            self._fade(self._H, self._tmp, step)
            self._fade(self._H8, self._tmp8, step)
            self._turn += step
        a = self._speaker_entry(now) + int(round((ahead_s + self.early_s) * FPS))
        self.counted, self.beat_entry, self.interval = self.counted + 1, a, h
        self._waiting.append((a, h, self._turn))
        while self._waiting and self._waiting[0][0] + NOTE_BEATS * self._waiting[0][1] <= self._n - 1:
            self._measure(*self._waiting.pop(0))
        if len(self._waiting) > WAITING:
            self._waiting.pop(0)
        # Both counts are updated on every beat; only the one shown reads the beats ahead. In the eight-beat count a
        # beat k steps ahead lands on state (p + k) % 8, which carries evidence only when it is even (a true beat).
        n = 8 if self.half else 4
        look = self._look8 if self.half else self._look
        look.fill(0.0)
        K = int((self.lookahead_seconds * FPS - 2 * ibi) // ibi)
        for k in range(1, K + 1):
            if not self._features(int(round(a + k * ibi)), h):
                break
            self._evidence()
            for p in range(n):
                q = (p + k) % n
                if n == 4:
                    look[p] += W_AHEAD * self._e[q]
                elif q % 2 == 0:
                    look[p] += W_AHEAD * self._e[q // 2]
        np.add(S8 if self.half else S, look, out=look)
        H, w = (self._H8, 2.0 * W_HABIT) if self.half else (self._H, W_HABIT)     # in eights a position is fed every other beat
        for p in range(n):
            look[p] += w * H[p]
        self._pos = int(np.argmax(look)) // 2 + 1 if self.half else int(np.argmax(look)) + 1
        self._last = t_beat

    @staticmethod
    def _move(S: np.ndarray, tmp: np.ndarray, step: int) -> None:
        """The count moves on by `step` positions, with a chance EPS of jumping to any other state."""
        n = len(S)
        total = float(np.logaddexp.reduce(S))
        for p in range(n):
            tmp[p] = S[(p - step) % n]
        np.add(tmp, math.log(1.0 - EPS), out=tmp)
        np.logaddexp(tmp, math.log(EPS / (n - 1)) + total, out=S)
        S -= S.max()

    @staticmethod
    def _fade(H: np.ndarray, tmp: np.ndarray, step: int) -> None:
        """The habit moves on by `step` positions and fades."""
        n = len(H)
        for p in range(n):
            tmp[p] = H[(p - step) % n]
        np.multiply(tmp, 1.0 - 1.0 / HABIT_BEATS, out=H)

    # ------------------------------------------------------------------ per tick

    def update(self, now: float, dt: float, rises: Any, levels: Any, is_beat: bool, phase: float, bpm: float,
               signals: Any, notes: Optional[Any] = None) -> None:
        """One tick. `rises`: the rise of each band this tick (dE); `levels`: the level of each band; `is_beat`,
        `phase`, `bpm`: the speaker flywheel after this tick (a beat fires when the phase wraps); `notes`: the
        strength of the 12 notes this tick (without them the change of notes is not used)."""
        self._store(now, rises, levels, notes)
        if now - self._t0 < self.lookahead_seconds:
            return                                                # the music has not reached the speakers: None
        rate = max(1.0, float(bpm)) / 60.0                        # flywheel beats a second
        if is_beat:
            if self._pre:
                self._pre = False                                 # counted EARLY_TICKS ahead already
            else:
                self._beat(now, 0.0)
        elif self._pre:
            if phase < 0.5:                                       # the phase wrapped without a beat
                self._pre = False
        elif phase > 0.5 and phase + EARLY_TICKS * rate * dt >= 1.0:
            self._beat(now, (1.0 - phase) / rate)
            self._pre = True
        if signals is not None:
            signals.bar_position = self._pos

    def update_from(self, analyzer: Any, now: float, dt: float) -> None:
        """One tick of the analyzer, after its beats and onset flux: the phase and tempo of the beats it plays."""
        beats = getattr(analyzer, "_beats", None)
        phase, bpm = beats.phase_and_bpm(analyzer) if beats is not None else (analyzer.speaker_phase, analyzer.bpm)
        ratio = float(getattr(analyzer, "effective_bpm", bpm)) / max(1.0, float(bpm))
        self.half = HALF_LO < ratio < HALF_HI
        self.early_s = max(0.0, float(getattr(beats, "_lead", 0.0)))      # only LiveBeatPlanner sends its beats early
        self.update(now, dt, analyzer.dE, analyzer.ingestion.multiband_fft_values, analyzer.is_beat,
                    phase, bpm, analyzer.signals, getattr(analyzer.ingestion, "chroma_values", None))
