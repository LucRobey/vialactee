"""
modes/Kit_mode_base.py - Base class and shared parts of the modes that show who is playing (level, voice, chord, snare).

Signals read from listener.signals: any slot a mode asks `Ears` for. None of these signals is rated by the owner yet
(docs/contracts/music_analyzer_contract.md, section 6.1, rule 6). Every slot can be empty (`None`): `Ears` then answers
with what the older parts of the listener know. The header of each mode lists its slots and their fallbacks.

Everything here works on one mode instance at a time and creates no array while the show runs (AXIOM-02).
Moved here from research/choreography/kit.py on 2027-01-01; the lab now imports it from here.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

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

    Reads `breakdown`. With live sound that slot turns on about 2 s after the last kick and off about 0.1 s after the first
    one that returns (music/LiveBreakdown.py); a lone deep hit in a long break can read as a return for a second.
    """

    LATE_S = 2.2

    def __init__(self, listener: Any) -> None:
        self.listener = listener
        self.late = self.LATE_S if is_live(listener) else 0.0
        self.away = self.landed = False
        self.gone = 0.0                     # seconds since the last kick, while away

    def __call__(self, dt: float, breakdown: Optional[bool] = None) -> bool:
        """Call once per frame. `breakdown` replaces the slot of that name when it is given."""
        said = bool(getattr(getattr(self.listener, "signals", None), "breakdown", False)) if breakdown is None else breakdown
        self.landed = self.away and not said
        self.gone = self.gone + dt if self.away and said else self.late if said else 0.0
        self.away = said
        return said


class Ears:
    """What one mode instance hears on this frame. `update()` once per frame, then read the fields."""

    def __init__(self, mode: Mode) -> None:
        self.mode = mode
        self.kick = self.snare = 0.0
        self.beat = False
        self.no_beat = self.breakdown = self.silent = False
        self.landed = False             # the kick is back, on this frame
        self.gone = 0.0                 # seconds since the last kick, in a break
        self._floor = Floor(mode.listener)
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
        self.snare = (0.7 if trusted and not even else 0.0) if snare is None else clamp(snare)
        self.since_kick = 0.0 if self.kick > 0.0 else self.since_kick + dt
        self.no_beat = self.flag("no_beat", False)
        self.breakdown = self._floor(dt, self.flag("breakdown", self.since_kick > 4.0))
        self.landed, self.gone = self._floor.landed, self._floor.gone


class KitMode(Mode):
    """A mode that adds bars and spots of light on black. Subclasses set up in `setup()` and draw in `draw(dt)`."""

    FRAME_DT: bool = True
    READS_RECORD: bool = True       # led by listener.signals: tools/choreography_matrix.py measures it with that record

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any, indexes: List[int],
                 rgb_list: np.ndarray, infos: Dict[str, Any]) -> None:
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)
        self.spatial = SegmentSpatialProfile(segment_name=segment_name, nb_of_leds=self.nb_of_leds,
                                             tags=infos.get("tags", ()), orientation=infos.get("orientation"))
        n = max(1, self.nb_of_leds)
        self.alt = self.spatial.altitude
        self.u = self.spatial.u                                      # along the strip; upward on a pillar
        self.uc = self.spatial.u_center                              # 0 at the centre, 1 at both ends
        self._place()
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

    def _place(self) -> None:
        self.role = self.spatial.role
        self.seg = self.spatial.seg_id
        self.upright = self.role in ("pillar", "composite")
        self.along = self.u if self.upright else self.uc             # "up" for a strip: upward, or outward from the centre

    def bind_segment_geometry(self, seg_id: Optional[str] = None, orientation: Optional[str] = None,
                              tags: Sequence[str] = (), coords_array: Optional[np.ndarray] = None) -> None:
        """Segment tells the mode where it is in the room, once it is built."""
        self.spatial.bind(seg_id, orientation, tags, coords_array)
        self._place()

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
