"""Shared parts for lab modes that listen to who is playing (level, voice, chord, snare).

Everything here works on one mode instance at a time and creates no array while the show runs. Every slot of the
music record can be empty (`None`); `Ears` then answers with what the older parts of the listener know.
None of the signals of listener.signals read here is rated by the owner yet.
"""
from __future__ import annotations

import math
from bisect import insort
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from modes.Mode import Mode
from utils.global_mode import SegmentSpatialProfile

PUNCH_GAP_S: float = 0.44       # between two full punches: never a fourth start within one second
SILENCE_RATE_HZ: float = 3.0
_NUMBERS = (bool, int, float, np.bool_, np.number)
_ROOTS: Dict[str, int] = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6,
                          "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}

# One fixed colour per musician, the same in every mode that shows the players.
BASS = np.array([70.0, 20.0, 255.0])
DRUMS = np.array([255.0, 25.0, 10.0])
OTHER = np.array([0.0, 230.0, 130.0])
VOICE = np.array([255.0, 150.0, 25.0])
WHITE = np.array([255.0, 255.0, 255.0])


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


def follow(value: float, target: float, up_s: float, down_s: float, dt: float) -> float:
    """`value` moved toward `target`, with one speed to rise and another to fall."""
    return value + (target - value) * (1.0 - math.exp(-dt / max(1e-4, up_s if target > value else down_s)))


def chord_parts(name: Any) -> Optional[Tuple[int, bool]]:
    """(root 0..11 with C = 0, is it minor) of a chord name such as G#:min; None for no chord."""
    if not isinstance(name, str):
        return None
    root, _, kind = name.partition(":")
    index = _ROOTS.get(root)
    return None if index is None else (index, kind.startswith("min"))


def hue_colour(hue: float, light: float = 1.0) -> np.ndarray:
    """A pure colour at `hue` (0..1). For constructors only: it creates an array."""
    h = 6.0 * (hue % 1.0)
    return 255.0 * light * np.clip([abs(h - 3.0) - 1.0, 2.0 - abs(h - 2.0), 2.0 - abs(h - 4.0)], 0.0, 1.0)


def chord_colours() -> np.ndarray:
    """(24, 3): the 12 major chords, then the 12 minor ones.

    The root gives the hue. The chords of one song are neighbours in harmony, a fifth apart, and here a fifth is
    more than half way round the colour wheel: that is on purpose, so that the chords of a song look different.
    """
    out = np.zeros((24, 3))
    for root in range(12):
        out[root] = hue_colour(root / 12.0)
        out[12 + root] = hue_colour(root / 12.0 + 0.03, 0.55)
    return out


class AutoRange:
    """Stretches a level over the low and high of the last seconds, never a range smaller than `least`."""

    def __init__(self, span_s: float = 20.0, least: float = 0.15) -> None:
        self.span_s, self.least = span_s, least
        self.lo = self.hi = -1.0

    def __call__(self, x: float, dt: float) -> float:
        if self.lo < 0.0:
            self.lo, self.hi = x, x
        leak = 1.0 - math.exp(-dt / self.span_s)
        self.lo = min(x, self.lo + leak * (x - self.lo))
        self.hi = max(x, self.hi + leak * (x - self.hi))
        span = max(self.least, self.hi - self.lo)               # a level that never moves reads 0.5
        return clamp((x - 0.5 * (self.lo + self.hi)) / span + 0.5)


class Hold:
    """A state believed only after it has lasted `on_s` (to switch on) or `off_s` (to switch off)."""

    def __init__(self, on_s: float, off_s: float, state: bool = False) -> None:
        self.on_s, self.off_s, self.state = on_s, off_s, state
        self.age = 0.0          # seconds since the last switch
        self._other = 0.0

    def __call__(self, raw: bool, dt: float) -> bool:
        self.age += dt
        self._other = self._other + dt if raw != self.state else 0.0
        if self._other > 0.0 and self._other >= (self.on_s if raw else self.off_s):
            self.state, self.age, self._other = raw, 0.0, 0.0
        return self.state


class Ration:
    """Grants a full punch at most every `gap_s`."""

    def __init__(self, gap_s: float = PUNCH_GAP_S) -> None:
        self.gap_s, self.since = gap_s, 10.0

    def tick(self, dt: float) -> None:
        self.since += dt

    def take(self) -> bool:
        if self.since < self.gap_s:
            return False
        self.since = 0.0
        return True


def is_live(listener: Any) -> bool:
    """True when the listener has no look-ahead: what it says about a sound comes after the sound."""
    ahead = getattr(getattr(listener, "analyzer", None), "lookahead_seconds", None)
    return isinstance(ahead, _NUMBERS) and float(ahead) < 1.0


class Floor:
    """Has the kick left, and is it back? `away` while it is gone, `landed` on the one frame where it returns.

    With live sound `breakdown` says it 2 to 4 s late, at both ends. The deep sound of the kick (`band_sub`) says it
    sooner: about 2 s after the last kick, and 0.1 to 0.4 s after the first one that returns. A lone deep hit in the
    middle of a break is not a return: either the deep sound was gone for LONG_S, or several hits must follow.
    With a look-ahead, or without band_sub, `breakdown` is used.
    """

    LOUD, QUIET_S, LONG_S = 0.6, 1.6, 4.0

    def __init__(self, listener: Any) -> None:
        self.listener, self.live = listener, is_live(listener)
        self.away = self.landed = False
        self.gone = 0.0                     # seconds since the kick was heard for the last time, while away
        self.high = 0.0                     # how strong the deep sound gets in this song
        self.quiet = 0.0
        self.hits = (-9.0, -9.0, -9.0)
        self.t = 0.0
        self.said = False
        self.deep = False

    def _slot(self, name: str) -> Optional[float]:
        value = getattr(getattr(self.listener, "signals", None), name, None)
        return float(value) if isinstance(value, _NUMBERS) else None

    def __call__(self, dt: float, breakdown: Optional[bool] = None) -> bool:
        """Call once per frame. `breakdown` replaces the slot of that name when it is given."""
        self.t += dt
        self.landed = False
        said = bool(self._slot("breakdown")) if breakdown is None else breakdown
        began, self.said = said and not self.said, said
        sub = self._slot("band_sub") if self.live else None
        if sub is None:
            self.gone = self.gone + dt if said else 0.0
            self.landed, self.away = self.away and not said, said
            return self.away
        drums = self._slot("drums_level")
        self.high = max(sub, self.high * math.exp(-dt / 40.0))
        deep = self.high > 0.5 and sub > self.LOUD * self.high and (drums is None or drums > 0.5)
        hit, self.deep = deep and not self.deep, deep
        waited = self.quiet
        self.quiet = 0.0 if deep else self.quiet + dt
        if hit:
            self.hits = (self.hits[1], self.hits[2], self.t)
        if self.away:
            self.gone += dt
            if hit and (waited > self.LONG_S or self.t - self.hits[0] < 2.0):
                self.away, self.landed = False, True
        elif self.high > 0.5 and self.quiet > self.QUIET_S or began:
            self.away, self.gone = True, self.quiet
        return self.away


class SnareAhead:
    """The snare to light now. With live sound the analyzer writes each snare after it was heard, and its light would
    come 0.23 s late; the drummer repeats, so the next snare is guessed from the ones 2, 4, 8 and 16 beats before, as
    music/LiveKick.py does for the kick. With a look-ahead the analyzer's snare is on time and passes unchanged.

    It cannot guess the first snares after a pause, nor a fill played once: those are not lit.
    """

    LAGS = (2.0, 4.0, 8.0, 16.0)
    HEARD_LATE_S = 5.0 / 60.0           # music/SnareSignal.py answers this long after the sound reached the analyzer
    NEAR_S = 0.06
    ALIVE_BEATS = 4.4

    def __init__(self, listener: Any) -> None:
        self.live, self.listener = is_live(listener), listener
        self.lamp_s = float(getattr(listener.analyzer, "hardware_latency", 0.0) or 0.0) if self.live else 0.0
        self.last = -1e9                                    # place of the last snare heard, counted in beats
        self.due: List[Tuple[float, float, float]] = []     # (place where it comes back, after how many beats, strength), in order
        self.t = self.beat_t = 0.0
        self.count, self.x, self.period = 0, 0.0, 0.5
        self.lit = -1e9

    def __call__(self, heard: float, beat: bool, bpm: Optional[float], dt: float) -> float:
        if not self.live:
            return heard
        self.t += dt
        if bpm is not None and bpm > 30.0:
            self.period = 60.0 / bpm
        if beat:
            passed = (self.t - self.beat_t) / self.period
            self.count += max(1, int(round(passed))) if passed < 8.0 else 64      # after a long silence: a new count
            self.beat_t = self.t
        before, self.x = self.x, self.count + (self.t - self.beat_t) / self.period
        if heard > 0.0:
            late = self.HEARD_LATE_S + float(getattr(self.listener, "dynamic_audio_latency", 0.0) or 0.0) + self.lamp_s
            self.last = self.x - late / self.period
            for lag in self.LAGS:
                insort(self.due, (self.last + lag, lag, heard))
        near, due = self.NEAR_S / self.period, self.due
        while due and due[0][0] < self.x - near:
            due.pop(0)
        if self.x - self.last > self.ALIVE_BEATS or self.x - self.lit < 0.2:
            return 0.0
        votes, power, now, seen = 0, 0.0, False, 0.0
        for place, lag, strength in due:
            if place > self.x + near:
                break
            now = now or before < place <= self.x           # one of them is exactly now
            if lag != seen:
                votes, power, seen = votes + 1, power + strength, lag
        if votes < 2 or not now:
            return 0.0
        self.lit = self.x
        return power / votes


class Ears:
    """What one mode instance hears on this frame. `update()` once per frame, then read the fields."""

    def __init__(self, mode: Mode) -> None:
        self.mode = mode
        self.kick = self.snare = 0.0
        self.beat = False
        self.no_beat = self.breakdown = self.silent = False
        self.landed = False             # the kick is back, on this frame
        self._floor = Floor(mode.listener)
        self._snares = SnareAhead(mode.listener)
        self.since_kick = 0.0
        self.energy = 0.0

    def slot(self, name: str) -> Optional[float]:
        value = getattr(getattr(self.mode.listener, "signals", None), name, None)
        return float(value) if isinstance(value, _NUMBERS) else None

    def level(self, name: str, fallback: str = "energy") -> float:
        """A 0..1 level; `fallback` is low, mid, high (a third of the 16-band spectrum) or energy."""
        value = self.slot(name)
        if value is not None:
            return clamp(value)
        if fallback == "energy":
            return self.energy
        bands = getattr(self.mode.listener, "asserved_fft_band", None)
        n = len(bands) if bands is not None else 0
        if bands is None or n < 3:
            return self.energy
        third = n // 3
        a, b = {"low": (0, third), "mid": (third, 2 * third), "high": (2 * third, n)}[fallback]
        return clamp(float(np.add.reduce(bands[a:b])) / (b - a))

    def flag(self, name: str, fallback: bool) -> bool:
        value = self.slot(name)
        return fallback if value is None else value > 0.0

    def chord(self) -> Any:
        return getattr(getattr(self.mode.listener, "signals", None), "chord", None)

    def update(self) -> None:
        listener, dt = self.mode.listener, self.mode.dt
        ctx = getattr(listener, "context", None)
        self.energy = clamp(float(getattr(ctx, "energy", 0.0) or 0.0)) if ctx is not None else 0.0
        self.silent = bool(getattr(ctx, "is_silent", False)) if ctx is not None else False
        tick = bool(getattr(listener, "is_beat", False))
        trusted = tick and float(getattr(listener, "beat_trust", 0.0) or 0.0) > 0.3
        even = int(getattr(listener, "beat_count", 0) or 0) % 2 == 0
        kick, snare, beat = self.slot("kick"), self.slot("snare"), self.slot("beat")
        self.kick = (0.7 if trusted and even else 0.0) if kick is None else clamp(kick)
        self.beat = tick if beat is None else beat > 0.0
        self.snare = (0.7 if trusted and not even else 0.0) if snare is None else clamp(self._snares(snare, self.beat, self.slot("bpm"), dt))
        self.since_kick = 0.0 if self.kick > 0.0 else self.since_kick + dt
        self.no_beat = self.flag("no_beat", False)
        self.breakdown = self._floor(dt, self.flag("breakdown", self.since_kick > 4.0))
        self.landed = self._floor.landed


class KitMode(Mode):
    """A lab mode that adds bars and spots of light on black. Subclasses set up in `setup()` and draw in `draw(dt)`."""

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any, indexes: List[int],
                 rgb_list: np.ndarray, infos: Dict[str, Any]) -> None:
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)
        self.spatial = SegmentSpatialProfile(segment_name=segment_name, nb_of_leds=self.nb_of_leds,
                                             tags=infos.get("tags", ()), orientation=infos.get("orientation"))
        n = max(1, self.nb_of_leds)
        self.role = self.spatial.role
        self.seg = self.spatial.seg_id
        self.upright = self.role in ("pillar", "composite")
        self.alt = self.spatial.altitude
        self.u = self.spatial.u                                      # along the strip; upward on a pillar
        self.uc = self.spatial.u_center                              # 0 at the centre, 1 at both ends
        self.along = self.u if self.upright else self.uc             # "up" for a strip: upward, or outward from the centre
        self.led = 1.0 / n                                           # length of one LED on `u`
        self.ears = Ears(self)
        self.t = 0.0
        self._acc = np.zeros((n, 3))
        self._tmp = np.zeros((n, 3))
        self._w = np.zeros(n)
        self._w2 = np.zeros(n)
        self._w_col = self._w[:, None]
        self._peak = np.zeros(n)
        self._peak_col = self._peak[:, None]
        self._colour = np.zeros(3)
        self._shown = 1.0
        self.setup()

    def setup(self) -> None:
        """Create the state of the mode."""

    def draw(self, dt: float) -> None:
        raise NotImplementedError

    def run(self) -> None:
        if self.nb_of_leds <= 0:
            return
        dt = self.dt
        self.t += dt
        self.ears.update()
        self._shown += self.alpha(SILENCE_RATE_HZ) * ((0.0 if self.ears.silent else 1.0) - self._shown)
        self._acc.fill(0.0)
        self.draw(dt)
        np.multiply(self._acc, self._shown * self.transition_scale, out=self._acc)
        np.max(self._acc, axis=1, out=self._peak)                    # too bright: keep the colour, scale the LED down
        np.maximum(self._peak, 255.0, out=self._peak)
        np.divide(255.0, self._peak, out=self._peak)
        np.multiply(self._acc, self._peak_col, out=self._acc)
        np.copyto(self.rgb_list, self._acc, casting="unsafe")

    # -- drawing: all of these add light ----------------------------------------------------------------
    def _paint(self, colour: Any, gain: float) -> None:
        np.multiply(colour, gain, out=self._colour)
        np.multiply(self._w_col, self._colour, out=self._tmp)
        np.add(self._acc, self._tmp, out=self._acc)

    def fill_all(self, colour: Any, gain: float) -> None:
        if gain > 0.002:
            self._w.fill(1.0)
            self._paint(colour, gain)

    def bar(self, along: np.ndarray, lo: float, hi: float, colour: Any, gain: float = 1.0, soft: float = 0.0) -> None:
        """Light between `lo` and `hi` of `along`, with edges `soft` wide (at least two LEDs, so it glides)."""
        if hi <= lo or gain <= 0.002:
            return
        edge = 1.0 / max(soft, 2.0 * self.led, 1e-3)
        np.subtract(along, lo, out=self._w)
        np.multiply(self._w, edge, out=self._w)
        np.clip(self._w, 0.0, 1.0, out=self._w)
        np.subtract(hi, along, out=self._w2)
        np.multiply(self._w2, edge, out=self._w2)
        np.clip(self._w2, 0.0, 1.0, out=self._w2)
        np.multiply(self._w, self._w2, out=self._w)
        self._paint(colour, gain)

    def spot(self, along: np.ndarray, centre: float, width: float, colour: Any, gain: float = 1.0) -> None:
        """A soft spot of light around `centre`."""
        if gain <= 0.002:
            return
        np.subtract(along, centre, out=self._w)
        np.multiply(self._w, 1.0 / max(width, self.led), out=self._w)
        np.multiply(self._w, self._w, out=self._w)
        np.negative(self._w, out=self._w)
        np.exp(self._w, out=self._w)
        self._paint(colour, gain)
