"""The stage of the lab: several shows drawn during one pass of one song.

A mode draws one strip. A transition or a show idea needs the whole room and several modes at once, so a `Show`
draws all 1,304 LEDs from `Layer`s (one mode on some strips) and from a few helpers. The song is played once
through the production Listener, and every show of that song is drawn on the way.

The song is played live (playback.py): no show knows what comes next. With `lookahead_s`, for a place where the
installation plays the music itself and delays it, `Stage.ahead` holds what the analyzer has already heard and the
speakers have not played yet: the lab plays the song twice and gives the first pass, 4 s of it, not 5, because the
analyzer needs about the last second to make up its mind. The installation keeps that to itself today. A show may use
it to be more precise, and must work when it is empty.

None of the signals of listener.signals read here is rated by the owner yet.
"""
from __future__ import annotations

import random
import subprocess
import time
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

import numpy as np

from research.choreography.feeds import FPS
from research.choreography.kit import clamp
from research.choreography.layout import Layout, load_layout
from research.choreography.playback import frame_shift, open_listener, play_tick

SR: int = 44100
AHEAD_S: float = 4.0


def load_song(path: str) -> np.ndarray:
    """Mono sound at 44.1 kHz, read with ffmpeg."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


class Moment(NamedTuple):
    """What the analyzer heard on one tick, for the shows that look ahead."""
    kick: Any
    vocal_present: Any
    chord: Any


class Stage:
    """The room, the listener, and the clock of one pass."""

    def __init__(self, listener: Any, layout: Optional[Layout] = None) -> None:
        self.listener = listener
        self.layout = layout or load_layout()
        self.total = self.layout.total
        self.x = self.layout.xy[:, 0] / 431.0
        self.alt = 1.0 - self.layout.xy[:, 1] / 245.0
        self.seg = {s.seg_id: slice(s.offset, s.offset + s.size) for s in self.layout.segments}
        self.along = np.concatenate([np.linspace(0.0, 1.0, s.size) for s in self.layout.segments])
        self.canopy = self.mask("h00", "h20", "h30")
        self.pillars = self.mask("v1", "v2", "v3", "v4")
        self.bridges = self.mask("h10", "h11", "h31", "h32")
        self.dt = 1.0 / FPS
        self.t = 0.0                            # song time at the speakers, in seconds
        self.ahead: List[Moment] = []           # the next 4 s, from the next frame on; empty when not known
        self.mood: Any = None

    def mask(self, *segments: str) -> np.ndarray:
        out = np.zeros(self.total)
        for name in segments:
            out[self.seg[name]] = 1.0
        return out

    def s(self, name: str, default: Any = 0.0) -> Any:
        value = getattr(self.listener.signals, name, None)
        return default if value is None else value

    def level(self, name: str) -> float:
        return clamp(float(self.s(name, 0.5)))

    def next_kicks(self) -> List[float]:
        """Seconds until each kick already heard and not played yet."""
        return [(i + 1) * self.dt for i, m in enumerate(self.ahead) if m.kick]


class Layer:
    """One mode on some strips (all of them by default). `draw()` returns the whole room, black elsewhere."""

    def __init__(self, stage: Stage, mode_cls: Any, segments: Optional[Sequence[str]] = None) -> None:
        self.frame = np.zeros((stage.total, 3), dtype=np.float64)
        self._parts = []
        for seg in stage.layout.segments:
            if segments is not None and seg.seg_id not in segments:
                continue
            rgb = np.zeros((seg.size, 3), dtype=np.int32)
            infos = {"tags": seg.tags, "orientation": seg.orientation}
            mode = mode_cls(mode_cls.__name__, seg.name, stage.listener, None, list(range(seg.size)), rgb, infos)
            self._parts.append((mode, rgb, self.frame[seg.offset : seg.offset + seg.size]))

    def draw(self) -> np.ndarray:
        for mode, rgb, part in self._parts:
            mode.render(buffer=rgb)
            np.clip(rgb, 0, 255, out=part)
        return self.frame


class Show:
    """A picture of the whole room. Subclasses set up in `setup()` and return (LEDs, 3) values from `draw()`."""

    uses_ahead: bool = False            # reads Stage.ahead when there is one

    def __init__(self, stage: Stage) -> None:
        self.stage = stage
        self.log: List[Tuple[float, str]] = []          # what the show decided, with the song time
        self.setup()

    def note(self, text: str) -> None:
        self.log.append((round(self.stage.t, 1), text))

    def setup(self) -> None:
        """Create the layers and the state."""

    def draw(self) -> np.ndarray:
        raise NotImplementedError


class _Ear(Show):
    """The first pass: draws nothing, writes down what the analyzer said."""

    def __init__(self, stage: Stage, record: List[Moment]) -> None:
        super().__init__(stage)
        self.record = record
        self.black = np.zeros((1, 3))

    def draw(self) -> np.ndarray:
        self.record.append(Moment(*(getattr(self.stage.listener.signals, slot, None) for slot in Moment._fields)))
        return self.black


def solo(mode_cls: Any, segments: Optional[Sequence[str]] = None) -> Callable[[Stage], Show]:
    """A show that is one mode on some strips."""
    class Solo(Show):
        def setup(self) -> None:
            self.layer = Layer(self.stage, mode_cls, segments)

        def draw(self) -> np.ndarray:
            return self.layer.draw()
    Solo.__name__ = mode_cls.__name__
    return Solo


def perform(mono: np.ndarray, shows: Dict[str, Tuple[Callable[[Stage], Show], Sequence[Tuple[float, float]]]],
            lookahead_s: float = 0.0, record: Optional[List[Moment]] = None,
            guard: bool = True) -> Dict[str, dict]:
    """Play a song once and keep, for each show, the frames of its passages [(start, end), ...] in seconds.

    `shows`: name -> (what builds the show, its passages). Every show is drawn from the start of the song, because
    several remember what they have heard. With `guard`, the frames go through the flash limit of Light Guard, the
    last step before the lamps of the installation: what is kept is what the room would show. `record` is filled by a
    first pass when there is a look-ahead and a show uses it. Returns name -> {"frames": uint8 array,
    "taken": share of the light the guard took away, "log": decisions, "draw_ms": mean time to draw one frame, "worst_ms"}.
    """
    from light_guard.flash_limit import FlashLimit
    from modes.Mode import Mode
    from mood.api import create_mood_service
    from tools.choreography_probe import OfflineClock

    if record is None and lookahead_s > 0.0 and any(getattr(make, "uses_ahead", False) for make, _ in shows.values()):
        record = []
        until = max(b for _, spans in shows.values() for _, b in spans) + AHEAD_S
        perform(mono, {"ear": (lambda stage: _Ear(stage, record), [(until - 0.1, until)])}, lookahead_s)
    random.seed(42)
    np.random.seed(42)
    lead = frame_shift(lookahead_s)
    last = int(round(max(b for _, spans in shows.values() for _, b in spans) * FPS))
    out: Dict[str, dict] = {}
    with OfflineClock() as clock:
        listener = open_listener(lookahead_s)
        mood = create_mood_service(auto_scene=True)
        Mode.bind_mood_colors(mood.colors())
        Mode.bind_mood_modifiers(mood.modifiers())
        try:
            stage = Stage(listener)
            stage.mood = mood
            cast = {name: make(stage) for name, (make, _) in shows.items()}
            kept: Dict[str, List[np.ndarray]] = {name: [] for name in shows}
            limits = {name: FlashLimit(stage.total) for name in shows} if guard else {}
            taken = {name: [0.0, 0.0] for name in shows}
            cost = {name: [0.0, 0.0, 0] for name in shows}
            for k in range(min(0, lead), last + lead):
                play_tick(listener, mono, k, clock, lookahead_s)
                scene = getattr(listener.context, "scene", None)
                mood.update(1.0 / FPS, str(getattr(scene, "value", scene)) if scene is not None else None)
                Mode.bind_mood_modifiers(mood.modifiers())
                i = k - lead
                if i < 0:
                    continue
                stage.t = i / FPS
                stage.ahead = record[i + 1 : i + 1 + int(AHEAD_S * FPS)] if record else []
                for name, show in cast.items():
                    began = time.perf_counter()
                    picture = show.draw()
                    spent = time.perf_counter() - began
                    c = cost[name]
                    c[0], c[1], c[2] = c[0] + spent, max(c[1], spent), c[2] + 1
                    spans = shows[name][1]
                    on = any(a * FPS <= i < b * FPS for a, b in spans)
                    if name in limits and len(picture) == stage.total and any((a - 2.0) * FPS <= i < b * FPS for a, b in spans):
                        before = np.clip(picture, 0, 255).astype(np.float32).reshape(-1)     # 2 s early: it counts over one second
                        after = limits[name].limit(before, stage.t, 255.0)
                        picture = after.reshape(-1, 3)
                        if on:
                            taken[name][0] += float(before.sum())
                            taken[name][1] += float(after.sum())
                    if on:
                        kept[name].append(np.clip(picture, 0, 255).astype(np.uint8))
            for name, show in cast.items():
                total, worst, n = cost[name]
                out[name] = {"frames": np.stack(kept[name]), "log": show.log, "taken": 1.0 - taken[name][1] / max(1.0, taken[name][0]) if guard else 0.0, "draw_ms": 1000 * total / max(1, n), "worst_ms": 1000 * worst}
        finally:
            Mode.reset_mood_colors()
            Mode.reset_mood_modifiers()
    return out
