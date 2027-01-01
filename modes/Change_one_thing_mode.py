"""
modes/Change_one_thing_mode.py - a picture has a place, a colour and a movement, and only one of them changes at a time.
Lead: transient
Secondary: beat

Every four bars one of the three changes and the two others carry on: first the colour, then the movement, then the
place. All three change together only when the kick returns after a break of more than 5 s. Nothing changes while the
kick is away. The movements are those of three modes of the show (Middle Bar, Rally, Chromatic Chaser), of which only
the light is kept: the colours are this mode's own.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    beat        fallback: the beats of the tracker
    breakdown   fallback: no kick for 4 s

Chosen by the owner on 2027-01-01 from the films of the choreography lab (the favourite). In the lab it was filmed as a
transition; it holds its own pictures, so in the show it is a Global Mode. No array is created in run().
"""
from typing import Any, Dict, Optional, Sequence
from weakref import WeakKeyDictionary

import numpy as np

from modes.Chromatic_chaser_mode import Chromatic_chaser_mode
from modes.Kit_mode_base import KitMode
from modes.Middle_bar_mode import Middle_bar_mode
from modes.Rally_mode import Rally_mode

CHANGE_BEATS: int = 16          # four bars
BREAK_S: float = 5.0            # a kick away for longer than this changes everything when it returns
CHANGE_S: float = 0.5           # a change is a short crossfade
COLOUR, MOVEMENT, PLACE = 1, 2, 0
PLACES = (frozenset(("v1", "v2", "v3", "v4")), frozenset(("h00", "h20", "h30", "v2", "v3")),
          frozenset(("h10", "h11", "h31", "h32", "v1", "v4")))
ROLES = (("pillar",), ("canopy", "pillar"), ("bridge", "pillar"))               # the same on another installation
COLOURS = np.array((((0.0, 230.0, 255.0), (90.0, 0.0, 255.0)),                  # at the centre of a strip, at its ends
                    ((255.0, 120.0, 0.0), (255.0, 0.0, 60.0)),
                    ((60.0, 255.0, 60.0), (0.0, 120.0, 200.0))))


class _Story:
    """What the room shows now. One for all the strips of a listener, so that they change together."""

    def __init__(self) -> None:
        self.now = [0, 0, 0]                                                    # place, colour, movement
        self.weight = [[1.0, 0.0, 0.0] for _ in range(3)]
        self.beats = 0
        self.next = COLOUR
        self._leader: Any = None                                                # the strip that moves the clock
        self._asked = 0                                                         # calls of the others since then

    def tick(self, mode: "Change_one_thing_mode", dt: float) -> None:
        """Called by every strip on every frame; only one of them moves the story on."""
        if mode.mode_id != self._leader:
            self._asked += 1
            if self._leader is not None and self._asked <= 64:                                               # the leader stopped: another takes over
                return
            self._leader = mode.mode_id
        self._asked = 0
        ears = mode.ears
        self.beats += int(ears.beat)
        if ears.landed and mode.gone > BREAK_S:
            for i in range(3):
                self.now[i] = (self.now[i] + 1) % 3
            self.beats = 0
        elif self.beats >= CHANGE_BEATS and not ears.breakdown:
            self.beats = 0
            self.now[self.next] = (self.now[self.next] + 1) % 3
            self.next = (self.next + 1) % 3
        step = dt / CHANGE_S
        for w, n in zip(self.weight, self.now):
            for i in range(3):
                w[i] = min(1.0, w[i] + step) if i == n else max(0.0, w[i] - step)


_STORIES: "WeakKeyDictionary[Any, _Story]" = WeakKeyDictionary()


class Change_one_thing_mode(KitMode):
    """Change One Thing: a place, a colour, a movement. Lead: transient (the hits move the light). Secondary: beat (every 16 beats, one change)."""

    IS_GLOBAL: bool = True
    LEAD: str = "transient"
    SECONDARY: tuple = ("beat",)

    def setup(self) -> None:
        story = _STORIES.get(self.listener)
        if story is None:
            story = _STORIES[self.listener] = _Story()
        self.story = story
        self.mode_id = id(self)
        self.gone = 0.0                                                         # how long the kick was away, when it lands
        n = max(1, self.nb_of_leds)
        parts: Sequence[Any] = (Middle_bar_mode, Rally_mode, Chromatic_chaser_mode)
        self._frames = [np.zeros((n, 3), dtype=np.int32) for _ in parts]
        self._moves = [cls(cls.__name__, self.segment_name, self.listener, None, list(range(self.nb_of_leds)), frame, self.infos)
                       for cls, frame in zip(parts, self._frames)]
        for mode in self._moves:
            mode.FRAME_DT = True
        self._top = np.zeros(n, dtype=np.int32)
        self._shape = np.zeros(n)
        self._shape_col = self._shape[:, None]
        self._ink = np.zeros((n, 3))
        self._near, self._far = np.zeros(3), np.zeros(3)
        self._ends = self.uc[:, None]
        self._room()

    def _room(self) -> None:
        known = self.seg in frozenset().union(*PLACES)
        self._here = [1.0 if self.role == "composite" or (self.seg in place if known else self.role in roles) else 0.0
                      for place, roles in zip(PLACES, ROLES)]

    def bind_segment_geometry(self, seg_id: Optional[str] = None, orientation: Optional[str] = None,
                              tags: Sequence[str] = (), coords_array: Optional[np.ndarray] = None) -> None:
        super().bind_segment_geometry(seg_id, orientation, tags, coords_array)
        self._room()

    def draw(self, dt: float) -> None:
        story = self.story
        story.tick(self, dt)
        self.gone = self.ears.gone
        places, colours, moves = story.weight
        here = sum(w * on for w, on in zip(places, self._here))
        self._shape.fill(0.0)
        for w, mode, frame in zip(moves, self._moves, self._frames):
            if w > 0.0:
                mode.render(buffer=frame)
                np.max(frame, axis=1, out=self._top)
                np.multiply(self._top, w * here / 255.0, out=self._w)
                np.add(self._shape, self._w, out=self._shape)
        if here <= 0.0:
            return
        self._near.fill(0.0)
        self._far.fill(0.0)
        for w, pair in zip(colours, COLOURS):
            np.multiply(pair[0], w, out=self._colour)
            np.add(self._near, self._colour, out=self._near)
            np.multiply(pair[1] - pair[0], w, out=self._colour)
            np.add(self._far, self._colour, out=self._far)
        np.multiply(self._ends, self._far, out=self._ink)
        np.add(self._ink, self._near, out=self._ink)
        np.multiply(self._ink, self._shape_col, out=self._acc)
