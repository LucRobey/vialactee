"""
music/LiveBeatPlanner.py - The beats of the main analyzer when the sound is live: the next beat is guessed ahead of time.

With the 5 s look-ahead, music/BeatPlanner.py hears a beat long before the speakers play it. In a bar there is no such
delay: the music comes from someone else's speakers and reaches the microphone when everybody hears it. The spectrum
window, the sound card and the lamps then add 0.1 to 0.2 s, so a light that answers a beat is always late. This planner
answers nothing: it follows the beats already heard, guesses when the next one comes, and lights it at that instant.
MultiBandOnsetAudioAnalyzer uses it when the look-ahead is under LIVE_BELOW_S (audio preset `mic`), through
`make_beat_planner()`. With the 5 s look-ahead nothing changes.

How, six times a second (every tick is 1/60 s; onsets, chain of beats and period are those of BeatPlanner):
- Grid: the last FIT_BEATS beats of the best chain are numbered, and a line time = base + number * period is fitted
  through them. Recent beats weigh more (FIT_TAU), beats far off the line less (FIT_SPREAD_S).
- Check: the onsets of the last COMB_S are folded at the current period. When another position in the beat has gathered
  clearly more of them than the grid's for about a second (COMB_RATIO, COMB_TAU_S), that position is taken. This is what
  finds a new song quickly: the chain still holds beats of the old one.
- Doubled slow songs: as in BeatPlanner, while the tempo judge says "half" only every other beat is played, the half
  with the most hats, snare and kick, with a small preference for the half being played (HALF_HOLD).
- Fixed ahead: a beat is fixed as soon as it is nearer than the delay to make up for (age of the sound heard +
  `led_latency` - `audio_output_latency`); later ones are guessed again next time.
- A wrong tempo kept by the flywheel is let go when the planner's own check has disagreed for UNLOCK_TICKS.
- Tap (music/TapTempo.py): while tapped beats are followed, they give the period and the position, and the music only
  nudges them.
- `is_real_beat` cannot be measured on a beat not heard yet: it is read on the last two beats heard. Silence for
  QUIET_S stops the beats.

Scores and what was tried: work_history/2026-12-24_live_beat.md. Real-time (AXIOM-02): arrays made in __init__.
"""
from __future__ import annotations

import math
from typing import Any, Optional

import numpy as np

from music.BeatPlanner import FPS, HALF_MIN_BPM, QUEUE, RING, BeatPlanner
from music.TapTempo import TapTempo

LIVE_BELOW_S: float = 1.0      # look-ahead under this: BeatPlanner has no time to commit a beat it has heard
PLAN_EVERY: int = 10           # ticks between two guesses
CHAIN_BEATS: int = 32          # beats of the chain read back
FIT_BEATS: int = 16            # beats the line is fitted on
FIT_MIN: int = 6               # fewer beats than this: no guess
FIT_TAU: float = 5.0           # a beat weighs 1/e less every 5 beats back
FIT_SPREAD_S: float = 0.025    # a beat this far off the line weighs half
COMB_S: float = 5.0            # onsets folded by the check
COMB_DECAY_S: float = 3.0      # the newest weigh more
COMB_RATIO: float = 1.25       # another position must gather this many times more onsets
COMB_TAU_S: float = 1.0        # ...over about this long
COMB_CAP: float = 4.0          # one onset counts at most this much
PERIOD_OFF: float = 0.08       # grid and tempo further apart than this: the chain is out of date
STALE_VOTE: float = 0.4        # what that adds to the check (log ratio)
HALF_HOLD: float = 0.1         # preference for the half being played (log10 of the rises)
MIN_GAP: float = 0.6           # two beats are at least this many periods apart
TAP_REACH: float = 0.15        # sounds within this share of a period of a tapped beat can pull it...
TAP_CLEAR: float = 1.3         # ...when they stand out this much from the average of the beat
UNLOCK_TICKS: int = 240        # own tempo against the flywheel's for 4 s: the flywheel searches again
QUIET_S: float = 2.0           # no onset above the real-beat floor for this long: no beat
_KERNEL = (0.25, 0.6, 1.0, 0.6, 0.25)      # an onset spreads over 2 ticks either side in the check


def make_beat_planner(lookahead_seconds: float, enabled: bool = True) -> BeatPlanner:
    """The planner for this look-ahead: guessing ahead when the sound is live, reading ahead otherwise."""
    return LiveBeatPlanner(enabled) if float(lookahead_seconds) < LIVE_BELOW_S else BeatPlanner(enabled)


class LiveBeatPlanner(BeatPlanner):
    """Guesses the next beats from the ones heard. Its clock is the music's: the time each sound was in the room."""

    every = PLAN_EVERY

    def __init__(self, enabled: bool = True) -> None:
        self.tap = TapTempo()
        self._ht = np.zeros(CHAIN_BEATS)                   # times of the chain's beats, oldest first
        self._hn = np.zeros(CHAIN_BEATS)                   # their numbers on the grid, 0 for the newest
        self._keep = np.zeros(QUEUE)
        self._win_n = int(COMB_S * FPS)
        self._cx = np.zeros(self._win_n)                   # onsets of the check, capped
        self._cs = np.zeros(self._win_n)                   # and spread
        self._cw = np.zeros(self._win_n)
        self._fold = np.zeros(self._win_n)
        self._foldw = np.zeros(self._win_n)
        super().__init__(enabled)

    def reset(self) -> None:
        super().reset()
        self.tap.release()
        self._lead = 0.0                                   # seconds between the music clock and the light
        self._vote = 0.0                                   # running log ratio of the check
        self._was_half = False
        self._half_at = 0.0                                # a beat of the half chosen last
        self._disagree = 0
        self._quiet = 0
        self._real = [False, False]                        # the last two beats heard: onset there or not
        self._tags = ["Bass/Kick", "Bass/Kick"]            # and their drum
        self._unheard: Optional[float] = None              # beat played whose sound has not been read yet

    # ------------------------------------------------------------------ the grid

    def _commit(self, k: int, T: float) -> None:
        """Guess the beats to come from the best chain ending in the last period."""
        now = float(self._tt[k % RING])
        n = self._read_chain(k, T)
        self._C -= float(self._C[k % RING])                # keep the scores small: only differences matter
        fitted = self._fit(n) if n >= FIT_MIN else None
        if self.tap.active:
            if fitted is None or not self.tap.follow(*fitted):
                self._pull_tap(k, T, now)
            self._fill(self.tap.base, self.tap.period, now)
            return
        if fitted is None:
            return
        base, period = self._check(k, T, now, *fitted)
        self._fill(*self._halve(k, n, base, period), now)

    def _pull_tap(self, k: int, T: float, now: float) -> None:
        """The chain follows other beats than the tapped ones: pull these toward the sounds gathered near them."""
        size = int(math.ceil(T))
        if not self._folded(k, T, size):
            return
        fold = self._fold[:size]
        mine = ((now - self.tap.base) * FPS) % (self.tap.period * FPS)
        reach = max(1, int(TAP_REACH * size))
        best, best_at = 0.0, 0
        for j in range(int(round(mine)) - reach, int(round(mine)) + reach + 1):
            v = float(fold[j % size]) * (1.0 - 0.5 * abs(j - mine) / reach)
            if v > best:
                best, best_at = v, j
        if best > TAP_CLEAR * float(fold.mean()):
            self.tap.nudge((mine - best_at) / FPS)

    def _read_chain(self, k: int, T: float) -> int:
        a = max(0, k - int(round(T)))
        s = a % RING
        b = a + int(np.argmax(self._C[s:s + (k - a + 1)]))
        n = 0
        while b >= 0 and k - b < RING - 4 and n < CHAIN_BEATS:
            self._chain[n] = b
            n += 1
            b = int(self._P[b % RING])
        self._chain[:n] = self._chain[:n][::-1]
        for i in range(n):
            self._ht[i] = self._tt[self._chain[i] % RING]
        return n

    def _fit(self, n: int) -> Optional[tuple]:
        """(base, period) in seconds of the line through the last beats."""
        first = max(0, n - FIT_BEATS)
        gaps = sorted(float(self._ht[i + 1] - self._ht[i]) for i in range(first, n - 1))
        mid = len(gaps) // 2
        med = gaps[mid] if len(gaps) % 2 else 0.5 * (gaps[mid - 1] + gaps[mid])
        if med <= 0.0:
            return None
        self._hn[n - 1] = 0.0
        for i in range(n - 2, first - 1, -1):
            self._hn[i] = self._hn[i + 1] - max(1, round(float(self._ht[i + 1] - self._ht[i]) / med))
        base, period, fitted = 0.0, med, False
        for _ in range(3):
            w = sx = sy = sxx = sxy = 0.0
            for i in range(first, n):
                x, y = float(self._hn[i]), float(self._ht[i]) - float(self._ht[n - 1])
                g = math.exp(x / FIT_TAU)
                if fitted:
                    g /= 1.0 + ((y - base - x * period) / FIT_SPREAD_S) ** 2
                w += g; sx += g * x; sy += g * y; sxx += g * x * x; sxy += g * x * y
            var = sxx - sx * sx / w
            if var <= 1e-9:
                return None
            period = (sxy - sx * sy / w) / var
            base = (sy - period * sx) / w
            fitted = True
        if not 0.7 * med < period < 1.4 * med:
            period = med
        return base + float(self._ht[n - 1]), period

    def _check(self, k: int, T: float, now: float, base: float, period: float) -> tuple:
        """The grid, or the position in the beat that has gathered clearly more onsets lately."""
        size = int(math.ceil(T))
        if not self._folded(k, T, size):
            return base, period
        fold = self._fold[:size]
        best = int(np.argmax(fold))
        mine = int(round(((now - base) * FPS) % (period * FPS))) % size
        here = max(float(fold[(mine + d) % size]) for d in (-1, 0, 1))
        vote = math.log((float(fold[best]) + 0.05) / (here + 0.05))
        if abs(period * FPS / T - 1.0) > PERIOD_OFF:
            d = abs(best - mine) % size
            vote = max(vote, 0.0 if min(d, size - d) < 0.12 * size else STALE_VOTE)
        self._vote += min(1.0, self.every / FPS / COMB_TAU_S) * (vote - self._vote)
        if self._vote > math.log(COMB_RATIO):
            return now - best / FPS, T / FPS
        return base, period

    def _folded(self, k: int, T: float, size: int) -> bool:
        """Fill _fold[j]: the onsets j ticks ago, one period before that, and so on. False when too little was heard."""
        n = min(self._win_n, k + 1)
        s = (k + 1 - n) % RING
        x, y, w = self._cx[:n], self._cs[:n], self._cw
        np.minimum(self._o[s:s + n], COMB_CAP, out=x)
        y.fill(0.0)
        for d, g in enumerate(_KERNEL):
            m = n - abs(d - 2)
            a, b = max(0, 2 - d), max(0, d - 2)
            np.multiply(x[a:a + m], g, out=w[:m])
            y[b:b + m] += w[:m]
        fold, part = self._fold[:size], self._foldw[:size]
        fold.fill(0.0)
        total, i = 0.0, 0
        while True:
            end = n - int(round(i * T))
            if end < size:
                break
            g = math.exp(-i * T / FPS / COMB_DECAY_S)
            np.multiply(y[end - size:end], g, out=part)
            fold += part[::-1]
            total += g
            i += 1
        if i < 3:
            return False
        fold /= total
        return True

    def _halve(self, k: int, n: int, base: float, period: float) -> tuple:
        """Every other beat of the grid while the song is judged doubled, else the grid."""
        if not (self._H[k % RING] and 60.0 / period >= HALF_MIN_BPM):
            self._was_half = False
            return base, period
        s0 = s1 = 0.0
        n0 = n1 = 0
        for i in range(n):
            f = self._rise_at(int(self._chain[i]))
            if round((float(self._ht[i]) - base) / period) % 2 == 0:
                s0 += f; n0 += 1
            else:
                s1 += f; n1 += 1
        if n0 == 0 or n1 == 0:
            return base, period
        better = s0 / n0 - s1 / n1
        if self._was_half:
            held = self._last_fired if self._last_fired is not None else self._half_at     # no beat played yet
            better += HALF_HOLD if round((held - base) / period) % 2 == 0 else -HALF_HOLD
        self._was_half = True
        self._half_at = base if better >= 0.0 else base + period
        return self._half_at, 2.0 * period

    def _fill(self, base: float, period: float, now: float) -> None:
        """Keep the beats already fixed (nearer than the lead); guess the next ones again."""
        fixed = now + self._lead
        m = 0
        for i in range(self._q_n):
            v = float(self._q[(self._q_r + i) % QUEUE])
            if v <= fixed and m < QUEUE:
                self._keep[m] = v
                m += 1
        last = float(self._keep[m - 1]) if m else (self._last_fired if self._last_fired is not None else -1e9)
        t = base + math.ceil((fixed - base) / period + 1e-9) * period
        end = fixed + self.every / FPS + period
        while t < end and m < QUEUE:
            if t - last > MIN_GAP * period:
                self._keep[m] = t
                m += 1
                last = t
            t += period
        self._q[:m] = self._keep[:m]
        self._q_r, self._q_n = 0, m

    # ------------------------------------------------------------------ one tick

    def play(self, a: Any, now: float, count: int) -> None:
        """One tick, right after the analyzer's flywheel. `count`: the analyzer's beat_count before the flywheel."""
        if not self.enabled:
            return
        a.beat_count = count                               # the flywheel's beats are not the ones played
        self._lead = getattr(a.ingestion, "dynamic_audio_latency", 0.0) + a.hardware_latency - a.lookahead_seconds
        heard = now - getattr(a.ingestion, "dynamic_audio_latency", 0.0)      # when this sound was in the room
        light = heard + self._lead                         # the instant of the music a light sent now will show
        self._listen(a, heard)
        judge = getattr(a, "_octave", None)
        self._forced_T = self.tap.period * FPS if self.tap.active else None
        self._plan(heard, a.dE, a.bpm, bool(judge is not None and judge.half))

        fired = False
        while self._q_n > 0 and self._q[self._q_r] <= light + 1e-9:
            self._last_fired = float(self._q[self._q_r])
            self._q_r = (self._q_r + 1) % QUEUE
            self._q_n -= 1
            fired = True
        if self._quiet >= QUIET_S * FPS:
            fired = False
        a.is_beat = fired
        a.is_real_beat = fired and (self._real[0] or self._real[1])
        a.is_dropped_beat = fired and not a.is_real_beat
        if fired:
            a.beat_count += 1
            a.current_beat_tag = self._tags[0]             # kick and snare mostly alternate: the drum of two beats ago
            self._unheard = self._last_fired
        if self._last_fired is not None:
            nxt = float(self._q[self._q_r]) if self._q_n > 0 else self._last_fired + 60.0 / max(1.0, self.bpm)
            self.next_in = max(0.0, nxt - light) if self._quiet < QUIET_S * FPS else None
            span = max(1e-3, nxt - self._last_fired)
            phase = min(0.999, max(0.0, (light - self._last_fired) / span))
            self.phase = phase if fired else max(self.phase, phase)           # a new guess never turns it back
            self.bpm = 60.0 / span

    def _listen(self, a: Any, heard: float) -> None:
        """What the newest sound says: silence, the last beat played there or not, a flywheel stuck on a wrong tempo."""
        loud = float(a.odf_buffer[-1]) >= a.config.real_beat_energy_floor
        self._quiet = 0 if loud else self._quiet + 1
        if self._quiet >= QUIET_S * FPS and self.tap.active:
            self.tap.release()
        if self._unheard is not None and heard - self._unheard >= 7.0 / FPS:
            a.is_real_beat = False
            self._validate(a, int(round((heard - self._unheard) * FPS)))
            self._real[0], self._real[1] = self._real[1], bool(a.is_real_beat)
            self._tags[0], self._tags[1] = self._tags[1], a.current_beat_tag
            self._unheard = None
        self._disagree = self._disagree + 1 if self._own_T is not None else 0
        if self._disagree > UNLOCK_TICKS:
            a._fly_count = 0
