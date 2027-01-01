"""
utils/cast.py - Shared building blocks for "cast" Global Modes (strip-as-fixture family).

A cast mode treats each part of the chandelier as one light fixture with an architectural identity
(group, mirror partner, build order) instead of sampling a continuous 2D field. Who plays what is worked
out from positions, for any chandelier, in utils/room.py. This module provides, with zero per-frame heap
allocation:

* ``build_fixtures``: the fixtures a single segment instance renders (1 for a whole strip, one per part
  for a strip that is cut).
* ``CastClock``: quantized musical step counter (beat-locked, with onset/timer fallback).
* ``render_fixture``: the shared fixture looks (snap, neon, rise, flash, steady).

Every decision is a pure function of (part, clock counters) so the independent segment instances agree
without sharing state (Cast Law C5 in docs/contracts/global_mode_contract.md).
"""

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np

from utils.room import CANOPY, PILLAR, RUNG, Part

# Colour slots into Mode.mood_colors (Law 9 complementary segregation by structure).
SLOT_PILLAR: int = PILLAR
SLOT_RUNG: int = RUNG
SLOT_CANOPY: int = CANOPY
OFF: int = -1

AXIS_FLOOR_UP: str = "floor_up"   # fill from LED 0 (physical floor on pillars, Law 10)
AXIS_CENTER: str = "center_out"   # fill from the strip centre outward

def mix_index(a: int, b: int, modulo: int) -> int:
    """Deterministic integer hash of (a, b) in [0, modulo): identical on every segment instance."""
    h = (a * 2654435761 + b * 40503 + 12345) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) % max(1, modulo)


class Fixture:
    """One renderable fixture: an LED slice standing for exactly one part of the cast."""

    __slots__ = ("start", "stop", "seg", "part", "pattern", "on", "age", "off_age", "slot")

    def __init__(self, start: int, stop: int, part: Part, pattern: int) -> None:
        self.start = start
        self.stop = stop
        self.seg = part.key
        self.part = part
        self.pattern = pattern
        self.on = False
        self.age = 0.0
        self.off_age = 99.0
        self.slot = part.family

    def reset(self) -> None:
        self.on = False
        self.age = 0.0
        self.off_age = 99.0


def _fill_coords(coord: np.ndarray, start: int, stop: int, axis: str) -> None:
    """Write the local [0, 1] fill coordinate of a fixture slice into ``coord`` (init/bind time only)."""
    length = stop - start
    if length <= 0:
        return
    local = np.linspace(0.0, 1.0, length) if length > 1 else np.zeros(1)
    coord[start:stop] = local if axis == AXIS_FLOOR_UP else np.abs(local * 2.0 - 1.0)


def build_fixtures(parts: Sequence[Part], nb_of_leds: int, coord: np.ndarray, phase_offset: float) -> List[Fixture]:
    """The fixtures of one segment instance, from its parts in the cast. Fills ``coord`` (bind time only)."""
    seed = int(phase_offset * 1000.0)
    fixtures: List[Fixture] = []
    for part in parts:
        start, stop = part.slice(max(0, int(nb_of_leds)))
        if stop <= start:
            continue
        _fill_coords(coord, start, stop, AXIS_FLOOR_UP if part.family == PILLAR else AXIS_CENTER)
        fixtures.append(Fixture(start, stop, part, (seed + 3 * part.order) % len(NEON_STRIKES)))
    return fixtures


class CastClock:
    """
    Quantized musical step counter shared (by determinism) across all segment instances.

    Locked (``rhythm_lock`` >= 0.45, exit < 0.30): one step per ``beat_count`` increment.
    Unlocked: one step per bass onset (refractory-gated) or, failing that, per energy-scaled timer,
    so cast modes never freeze when the flywheel loses lock (Cast Law C3).
    """

    __slots__ = ("step", "stepped", "since_step", "locked", "_last_beat_count", "_primed",
                 "refractory", "onset_threshold", "min_interval", "max_interval")

    def __init__(self, refractory: float = 0.25, onset_threshold: float = 0.30,
                 min_interval: float = 0.55, max_interval: float = 1.25) -> None:
        self.refractory = refractory
        self.onset_threshold = onset_threshold
        self.min_interval = min_interval
        self.max_interval = max_interval
        self.reset()

    def reset(self) -> None:
        self.step = 0
        self.stepped = False
        self.since_step = 0.0
        self.locked = False
        self._last_beat_count = 0
        self._primed = False

    @property
    def bar(self) -> int:
        return self.step // 4

    @property
    def beat_in_bar(self) -> int:
        return self.step % 4

    @property
    def phrase(self) -> int:
        return self.step // 16

    @property
    def step_in_phrase(self) -> int:
        return self.step % 16

    def update(self, beat_count: int, rhythm_lock: float, bass_flux: float,
               energy: float, dt: float, pace: float = 1.0) -> bool:
        """Advance by one frame; returns True on the frame a new step begins."""
        self.stepped = False
        self.since_step += dt
        if self.locked:
            if rhythm_lock < 0.30:
                self.locked = False
        elif rhythm_lock >= 0.45:
            self.locked = True
        if not self._primed:
            self._primed = True
            self._last_beat_count = beat_count
            return False
        if self.locked:
            fire = beat_count > self._last_beat_count
        else:
            e = 0.0 if energy < 0.0 else (1.0 if energy > 1.0 else energy)
            interval = (self.max_interval - (self.max_interval - self.min_interval) * e) / max(0.5, pace)
            onset = bass_flux >= self.onset_threshold and self.since_step >= self.refractory
            fire = onset or self.since_step >= interval
        self._last_beat_count = beat_count
        if fire:
            self.step += 1
            self.stepped = True
            self.since_step = 0.0
        return fire


# Fixture looks ------------------------------------------------------------------------------
LOOKS: Tuple[str, ...] = ("snap", "neon", "rise", "flash", "steady")
LOOK_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ("Snap (hard cut)", "snap"),
    ("Neon Tube (strike flicker)", "neon"),
    ("Rise (fill from base)", "rise"),
    ("Flash (strike and fade)", "flash"),
    ("Steady (no strike, plain colour)", "steady"),
)
LOOK_FRAME_S: float = 1.0 / 30.0   # look timing is authored in 30 FPS hardware frames
NEON_STRIKES: Tuple[Tuple[float, ...], ...] = (
    (0.0, 0.55, 0.0, 1.0),
    (0.4, 0.0, 0.8, 0.0),
    (0.0, 0.0, 0.7, 0.2),
    (0.6, 0.0, 1.0, 0.0),
)
NEON_RELEASE: Tuple[float, ...] = (0.35, 0.0, 0.2)
_WHITE: float = 255.0


def _fill(target: np.ndarray, start: int, stop: int, color: np.ndarray, gain: float, scratch: np.ndarray) -> None:
    np.multiply(color, gain, out=scratch)
    target[start:stop] = scratch


def render_fixture(
    look: str, fx: Fixture, target: np.ndarray, color: np.ndarray, scratch: np.ndarray,
    coord: np.ndarray, mask: np.ndarray, rise_time: float, trail: float,
) -> None:
    """Render one fixture into ``target`` (float64, (n, 3)) in place. Off pixels are pure black."""
    a, b = fx.start, fx.stop
    if look == "steady":                          # no strike crest, no decay: plain on / off
        if fx.on:
            target[a:b] = color
        else:
            target[a:b] = 0.0
        return
    if not fx.on:
        gain = 0.0
        if look == "neon":
            k = int(fx.off_age / LOOK_FRAME_S)
            if k < len(NEON_RELEASE):
                gain = NEON_RELEASE[k]
        if gain <= 0.0:
            target[a:b] = 0.0
        else:
            _fill(target, a, b, color, gain, scratch)
        return

    frame = int(fx.age / LOOK_FRAME_S)
    if frame == 0:
        target[a:b] = _WHITE                      # Law 3 white crest: exactly the strike frame
        if look == "rise":
            np.less_equal(coord[a:b], 0.15, out=mask[a:b])
            np.multiply(target[a:b], mask[a:b, np.newaxis], out=target[a:b])
        return

    if look == "neon":
        strike = NEON_STRIKES[fx.pattern]
        gain = strike[frame - 1] if frame - 1 < len(strike) else 1.0
        _fill(target, a, b, color, gain, scratch)
    elif look == "rise":
        target[a:b] = color
        frac = fx.age / max(1e-3, rise_time)
        if frac < 1.0:
            np.less_equal(coord[a:b], frac, out=mask[a:b])
            np.multiply(target[a:b], mask[a:b, np.newaxis], out=target[a:b])
    elif look == "flash":
        gain = math.exp(-fx.age / max(0.05, 0.30 * trail))
        if gain < 0.04:
            target[a:b] = 0.0
        else:
            _fill(target, a, b, color, gain, scratch)
    else:
        target[a:b] = color


def look_setting(default: str) -> Dict[str, object]:
    """Settings-schema descriptor for the shared ``look`` list control."""
    return {
        "key": "look",
        "label": "Fixture Look",
        "control": "list",
        "valueType": "string",
        "default": default,
        "options": [{"label": label, "value": value} for label, value in LOOK_OPTIONS],
        "attr": "look",
    }
