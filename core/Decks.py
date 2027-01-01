"""
core/Decks.py - Deck A, Deck B and the crossfader between them.

Each deck has everything a scene needs: its own segments with their effects, its own transition sector,
its own mood. Both draw at every frame, on strips of their own (DeckStrip). The crossfader then makes the
one picture that goes to the lamps. So a scene is prepared on a deck without changing any lamp.

- Deck:    one deck. It has the names that core/PanelCommands.py and core/TransitionBridge.py use on
           Mode_master, so both work on a deck too.
- Decks:   the two decks and the crossfader: 0 is Deck A, 1 is Deck B.
- OnStage: makes `mode_master.transitions` and the like mean the deck on stage.

The deck on stage is the one that a fade brings in, or the one nearer to the crossfader. Only that one
changes its look by itself: a look prepared on the other goes on stage as it is.
"""
import logging
import random
import time
from typing import Any, Dict, Iterator, List, Optional, Tuple

import numpy as np

import core.ChandelierSegments as ChandelierSegments
import core.PanelCommands as PanelCommands
import core.Segment as Segment
import core.StoragePlaces as StoragePlaces
import core.TransitionBridge as TransitionBridge
from config.coherence_loader import load_coherence_config
from core.EffectGuard import BrokenEffects, StepGuard
from core.ScenePlay import ScenePlayer
from modes.Mode import Mode
from mood.api import create_mood_service
from transitions.api import AVAILABLE_TRANSITIONS, create_transition_service

logger = logging.getLogger("Decks")

SMOOTH, SOFT, ANY, CUT = "smooth", "soft", "any", "cut"
SMOOTH_TECHNIQUE = "fade_in_out"
SOFT_TECHNIQUES = (
    SMOOTH_TECHNIQUE, "breath_dip", "silk_wipe", "silk_wipe_reverse", "iris_open", "iris_close", "ember_dissolve",
    "luma_melt", "prism_sweep", "pendulum_sweep", "vertical_wipe", "wipe_left_to_right", "wipe_right_to_left",
    "box_wipe", "spiral",
)
ANY_TECHNIQUES = tuple(name for name in AVAILABLE_TRANSITIONS if name != "AUTO")
FADES = (SMOOTH, SOFT, ANY, CUT) + ANY_TECHNIQUES
LONGEST_FADE_S = 60.0
DESK = "desk"        # section of the saved setup: {"fade", "time"}
HURRY_S = 0.5       # what is left of a fade when another scene is asked for meanwhile


class DeckStrip:
    """Where the segments of one deck write: one output of the lamps, before the crossfader."""

    def __init__(self, deck: "Deck", output: Any, size: int) -> None:
        self.data = np.zeros((size, 3), dtype=np.uint8)
        self._deck = deck
        self._tell = getattr(output, "set_segment_mode", None)

    def __len__(self) -> int:
        return len(self.data)

    def __getitem__(self, index: Any) -> np.ndarray:
        return self.data[index]

    def __setitem__(self, index: Any, value: Any) -> None:
        self.data[index] = value

    def __array__(self, dtype: Any = None, copy: Any = None) -> np.ndarray:
        return np.array(self.data, dtype=dtype)

    def set_segment_mode(self, segment: str, effect: str, target: Optional[str] = None) -> None:
        """The simulator writes the name of the effect beside each strip: those of the deck on stage."""
        if self._tell is not None and self._deck.on_stage:
            self._tell(segment, effect, target)


class Deck:
    def __init__(self, name: str, mode_master: Any, outputs: Any, broken: BrokenEffects) -> None:
        self.name = name
        self.on_stage = False
        self._mode_master = mode_master
        self.infos: Dict[str, Any] = mode_master.infos
        self.listener = mode_master.listener
        self.broken_effects = broken
        self._room_bounds = mode_master._room_bounds
        self._storage_place: str = StoragePlaces.FREE.name      # "" while a room effect picked by hand is playing
        self._use_global_modes = False
        self.by_hand: Optional[Dict[str, Any]] = None           # a person holds the light of this deck: core/ByHand.py
        self.segments_list: List[Segment.Segment] = []
        self.strips: List[DeckStrip] = []
        self._make_segments(outputs)
        self.pictures = [strip.data for strip in self.strips]
        self.transitions = create_transition_service(self.infos)
        self.follow_when()
        self.mood = create_mood_service(auto_scene=True)        # auto_scene is a code default (off) in mood.api
        self._quiet_draw = StepGuard(f"transitions of Deck {name}")

    # What the shared code expects of a Mode_master, beyond the attributes above.
    @property
    def _storage_places(self) -> Dict[str, Any]:
        return self._mode_master._storage_places

    @property
    def _state_dirty(self) -> bool:
        return self._mode_master._state_dirty

    @_state_dirty.setter
    def _state_dirty(self, value: bool) -> None:
        self._mode_master._state_dirty = value

    @property
    def when(self) -> Any:
        return self._mode_master.when

    def follow_when(self) -> None:
        """An effect or a transition has another place on the map: the next draw counts with it."""
        self.transitions.set_when(self.when.effects, self.when.transitions)

    def _get_effective_mode_settings(self, overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Dict[str, Any]]:
        return self._mode_master._get_effective_mode_settings(overrides)

    def _find_segment_by_name(self, name: str) -> Optional[Segment.Segment]:
        return next((s for s in self.segments_list if name in (s.name, s.id)), None)

    def _push_installation(self) -> None:
        """Describe the segments of this deck to its transition sector."""
        self.transitions.set_installation(TransitionBridge.build_installation_snapshot(
            self.segments_list, self._room_bounds, global_only=self._use_global_modes))

    def _make_segments(self, outputs: Any) -> None:
        layout = self._mode_master.chandelier
        for number, output in enumerate(outputs, start=1):
            self.strips.append(DeckStrip(self, output, sum(strip["size"] for strip in layout.get(f"segs_{number}", ()))))
        self.segments_list = ChandelierSegments.make(
            layout, self.strips, self.listener, self.infos, self.broken_effects, self._mode_master.calm)

    def chandelier_zones(self) -> List[Dict[str, Any]]:
        return self._mode_master.chandelier_zones()

    def begin(self) -> None:
        """At the start of the program: the rules, then a first look, without a fade."""
        try:
            self.transitions.configure(load_coherence_config(self.infos))
            self._push_installation()
        except Exception as exc:
            logger.warning("(DK) Could not load coherence policy, using default: %s", exc)
            self.transitions.configure(None)  # type: ignore[arg-type]
            self._push_installation()
        first_look = self.transitions.allocate_initial(self._mode_master.music_now())
        self.use_its_colours()
        for segment in self.segments_list:
            effects = self.broken_effects.healthy(segment.modes)
            segment.change_mode(first_look.get(segment.name) or first_look.get(segment.id)
                                or (random.choice(effects) if effects else "Rainbow"))
            segment.change_way(random.choice(["UP", "DOWN"]))

    def use_its_colours(self) -> None:
        """The effects read the mood of one deck at a time: the one that is working now."""
        Mode.bind_mood_colors(self.mood.colors())
        Mode.bind_mood_modifiers(self.mood.modifiers())

    def load(self, scene: str) -> str:
        """Put a scene here with a first look, at once. Returns "" or why not: the scene before then stays."""
        problem = PanelCommands.start_storage_place(self, scene, start=False)
        if not problem:
            self.draw_look()
        return problem

    def draw_look(self) -> None:
        """Another look of its scene, at once and without a fade: for a deck that nobody sees."""
        self.use_its_colours()
        look = self.transitions.allocate_initial(self._mode_master.music_now())
        for segment in self.segments_list:
            effect = look.get(segment.name) or look.get(segment.id)
            if effect:
                segment.force_mode(effect)
        self._push_installation()
        self._state_dirty = True

    def draw(self, dt: float, profiler: Any) -> None:
        self.use_its_colours()
        status, blend = self.transitions.get_status(), self.transitions.blend
        if not (profiler.active and profiler.track_slowest_mode):
            for segment in self.segments_list:
                segment.update(status, blend, dt=dt)
            return
        for segment in self.segments_list:
            start = time.perf_counter()
            segment.update(status, blend, dt=dt)
            profiler.record_slowest_mode(segment.name, segment.activ_mode, time.perf_counter() - start)

    def change_looks(self, dt: float, music: Any, by_itself: bool) -> None:
        """Advance the change of look. Without `by_itself`, only a change already asked for goes on."""
        if self.by_hand is not None:
            return
        if self.broken_effects.changed:
            TransitionBridge.leave_out_broken_effects(self)
        if not by_itself:
            status = self.transitions.get_status()
            if not (status.is_in_transition or status.is_pending):
                return
        self.use_its_colours()
        orders = self.transitions.update(dt, music)
        if orders is not None:
            self.transitions.acknowledge(TransitionBridge.apply_orders(self, orders))


class OnStage:
    """`mode_master.<name>` is `<name>` of the deck on stage."""

    def __set_name__(self, owner: type, name: str) -> None:
        self._name = name

    def __get__(self, mode_master: Any, owner: Optional[type] = None) -> Any:
        return self if mode_master is None else getattr(mode_master.decks.live, self._name)

    def __set__(self, mode_master: Any, value: Any) -> None:
        setattr(mode_master.decks.live, self._name, value)


class Fade:
    def __init__(self, start: float, goal: float, seconds: float, technique: str) -> None:
        self.start, self.goal, self.seconds, self.technique = start, goal, seconds, technique
        self.elapsed = 0.0


class Decks:
    def __init__(self, mode_master: Any) -> None:
        self._outputs = mode_master.leds_list
        self._setup = mode_master.setup
        first = BrokenEffects()
        self.a = Deck("A", mode_master, self._outputs, first)
        self.b = Deck("B", mode_master, self._outputs, first.for_another_deck())
        self.position = 0.0
        self.fade: Optional[Fade] = None
        self.live = self.a
        self.a.on_stage = True
        self._home = self.a         # the deck that was alone on stage last: the picture that a fade starts from
        self._wanted: Optional[Tuple[str, str, float]] = None    # asked for during a fade: comes in right after
        self.failed = ""            # why the scene asked for during a fade did not come
        self._mix = MixTable(self.a)
        self._guard = StepGuard("crossfader")

    def __iter__(self) -> Iterator[Deck]:
        return iter((self.a, self.b))

    def __getitem__(self, name: str) -> Deck:
        return {"A": self.a, "B": self.b}[name]

    @property
    def hidden(self) -> Deck:
        return self.b if self.live is self.a else self.a

    @property
    def at_rest(self) -> bool:
        """One deck is alone on stage and nothing is coming."""
        return self.fade is None and self._wanted is None and self.position == self._end(self.live)

    def _end(self, deck: Deck) -> float:
        return 0.0 if deck is self.a else 1.0

    # ---- at every frame ----

    def draw(self, dt: float, profiler: Any) -> None:
        for deck in self:
            deck.draw(dt, profiler)
        with self._guard:
            self._move_on(dt)
        self._send()

    def change_looks(self, dt: float, music: Any) -> None:
        """No look changes by itself during a fade: the picture that comes in is the one that was prepared."""
        for deck in self:
            with deck._quiet_draw:
                deck.mood.update(dt, music.scene)
                deck.change_looks(dt, music, by_itself=deck is self.live and self.fade is None)
        self.live.use_its_colours()

    def _move_on(self, dt: float) -> None:
        fade = self.fade
        if fade is not None:
            fade.elapsed += dt
            part = 1.0 if fade.elapsed >= fade.seconds else fade.elapsed / fade.seconds
            self.position = fade.start + (fade.goal - fade.start) * part
            if part == 1.0:
                self.position, self.fade = fade.goal, None
                self._home = self.live
        elif self._wanted is not None:
            scene, kind, seconds = self._wanted
            self._wanted = None
            self.failed = self.play(scene, kind, seconds)

    def _send(self) -> None:
        """The picture of the lamps. A transition that fails is replaced by a plain mix."""
        progress = abs(self.position - self._end(self._home))
        if progress == 0.0:
            pictures = self._home.pictures
        else:
            coming = self.b if self._home is self.a else self.a
            technique = self.fade.technique if self.fade is not None else ""
            pictures = self._mix.blend(self._home, coming, progress, technique)
        for output, picture in zip(self._outputs, pictures):
            output[0:len(picture)] = picture

    # ---- what a person or a Cue List asks ----

    def saved_fade(self) -> Dict[str, Any]:
        """The fade of the desk, for Auto Fade and for a scene that is clicked."""
        saved = self._setup.get(DESK, {})
        kind, seconds = (saved.get("fade"), saved.get("time")) if isinstance(saved, dict) else (None, None)
        good = type(seconds) in (int, float) and 0 <= seconds <= LONGEST_FADE_S
        return {"fade": kind if kind in FADES else SMOOTH, "time": seconds if good else 2.0}

    def _put_on_stage(self, deck: Deck) -> None:
        if deck is self.live:
            return
        before, self.live = self.live, deck
        before.on_stage, deck.on_stage = False, True
        deck.transitions.set_locked(before.transitions.get_status().is_locked)      # HOLD is for the show, not for a deck
        deck.transitions.restart_interval()
        deck._state_dirty = True
        controller = getattr(self._outputs[0], "set_transition_controller", None) if len(self._outputs) else None
        if controller is not None:
            controller(deck.transitions)
            self._outputs[0].set_mood_controller(deck.mood)

    def fade_to(self, deck: Deck, kind: str = SMOOTH, seconds: float = 2.0) -> None:
        """Bring this deck on stage."""
        self._wanted = None
        self._put_on_stage(deck)
        goal = self._end(deck)
        if self.position == goal and self.fade is None:
            return
        whole = self.position == self._end(self._home) and self._home is not deck
        # From the middle, only a plain mix goes on from the picture that is there now.
        technique = self._technique(kind) if whole else ""
        seconds = 0.0 if kind == CUT else min(max(float(seconds), 0.0), LONGEST_FADE_S)
        self.fade = Fade(self.position, goal, seconds, technique)

    @staticmethod
    def _technique(kind: str) -> str:
        if kind in (SOFT, ANY):
            return random.choice(SOFT_TECHNIQUES if kind == SOFT else ANY_TECHNIQUES)
        return kind if kind in ANY_TECHNIQUES else SMOOTH_TECHNIQUE

    def move(self, position: float) -> None:
        """The crossfader, moved by hand: always a plain mix."""
        self.fade = self._wanted = None
        self.position = min(1.0, max(0.0, float(position)))
        self._put_on_stage(self.a if self.position < 0.5 else self.b)
        if self.position in (0.0, 1.0):
            self._home = self.live

    def play(self, scene: str, kind: str = SMOOTH, seconds: float = 2.0) -> str:
        """Bring a scene on stage, with the other deck. Returns "" or why it cannot."""
        if scene not in self.live._storage_places:
            return f"No scene is called {scene!r}."
        if self.live._storage_place == scene:
            self._wanted = None
            if self.fade is None and self.position != self._end(self.live):
                self.fade_to(self.live, kind, seconds)
            return ""
        if self.fade is not None or self.position != self._end(self.live):
            # Both decks are seen now. The free one is known in a moment, and the scene goes there.
            if self.fade is None:
                self.fade_to(self.live, SMOOTH, HURRY_S)
            else:
                fade = self.fade
                left = fade.seconds - fade.elapsed
                if left > HURRY_S:      # same place, faster from here
                    self.fade = Fade(self.position, fade.goal, HURRY_S, fade.technique)
            self._wanted = (scene, kind, seconds)
            return ""
        if self.hidden._storage_place != scene:
            problem = self.hidden.load(scene)
            if problem:
                return problem
        self.fade_to(self.hidden, kind, seconds)
        return ""

    def forget_wanted(self) -> None:
        """The scene asked for during this fade does not come after it."""
        self._wanted = None

    def load(self, deck: Deck, scene: str) -> str:
        """Put a scene on a deck. On the one on stage, the lights change to it from the next beat."""
        if self.fade is not None or self._wanted is not None:
            return "A fade is going on. Wait for its end."
        if deck is self.live:
            return "" if deck._storage_place == scene else PanelCommands.start_storage_place(deck, scene)
        if self.live._storage_place == scene:
            return f"This scene is already on Deck {self.live.name}."
        return deck.load(scene)

    def new_look(self, deck: Deck, without: str = "") -> str:
        """`without`: this effect does not come back in this one look."""
        if deck.by_hand is not None:
            return "This light is played by hand. Go back to the show, or choose a scene."
        if deck is not self.live:
            if self.fade is not None:
                return "A fade is going on. Wait for its end."
            deck.draw_look()
            return ""
        if deck.transitions.get_status().is_locked:
            return "The look is on HOLD."
        problem = ScenePlayer.of(deck).leave_out(without) if without else ""
        if not problem:
            deck.transitions.request_next(without=without)
        return problem

    def start_on(self, name: str) -> None:
        """This deck alone on stage, at once: after a restart."""
        self.fade = self._wanted = None
        self._put_on_stage(self[name])
        self.position, self._home = self._end(self.live), self.live

    def pictures(self) -> bytes:
        """R, G, B of each lamp on Deck A, then on Deck B, before the crossfader."""
        return b"".join(picture.tobytes() for deck in self for picture in deck.pictures)


class MixTable:
    """The picture between two decks. Every array is made once (AXIOM-02)."""

    def __init__(self, deck: Deck) -> None:
        sizes = [len(strip) for strip in deck.strips]
        self._base = [np.zeros((size, 3), dtype=np.int32) for size in sizes]
        self._coming = [np.zeros((size, 3), dtype=np.int32) for size in sizes]
        self._part = [np.zeros((size, 3), dtype=np.float64) for size in sizes]
        self._pieces = []       # one for each strip of the chandelier, because a transition runs along it
        self._blend = deck.transitions.blend
        numbers = {id(strip): number for number, strip in enumerate(deck.strips)}
        for segment in deck.segments_list:
            number, first, last = numbers[id(segment.leds)], min(segment.indexes), max(segment.indexes)
            way = slice(None, None, 1 if segment.indexes[0] == first else -1)       # as the effects see it (AXIOM-03)
            self._pieces.append((self._base[number][first:last + 1][way], self._coming[number][first:last + 1][way],
                                 segment.coords_array))
        self._guard = StepGuard("transition of the crossfader")

    def blend(self, base: Deck, coming: Deck, progress: float, technique: str) -> List[np.ndarray]:
        for number, target in enumerate(self._coming):
            np.copyto(target, coming.pictures[number])
            np.copyto(self._base[number], base.pictures[number])
        if technique and progress < 1.0:
            with self._guard:
                for old, new, places in self._pieces:
                    self._blend(old, new, progress, technique, places)
                for picture in self._base:
                    np.clip(picture, 0, 255, out=picture)
                return self._base
            for number, picture in enumerate(self._base):       # it failed half way
                np.copyto(picture, base.pictures[number])
        for picture, target, part in zip(self._base, self._coming, self._part):
            np.subtract(target, picture, out=part)
            part *= progress
            part += picture
            np.copyto(picture, part, casting="unsafe")
        return self._base
