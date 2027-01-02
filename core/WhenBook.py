"""
core/WhenBook.py - When each effect and each transition comes up: its place on the map of the page Create.

A place is a style (-2 rock .. 2 electronic) and a moment (-1 calm, 0 any, 1 strong): `When` in transitions/api.py. The
first places are guesses that come with the app (config/modes.json, transitions/catalog). Those that a person moved are kept in
the section `when` of the saved setup, and win. What a place does to the draw is in transitions/when.py.
"""
import logging
from typing import Any, Dict, Optional

import core.TransitionBridge as TransitionBridge
from core.SetupStore import SetupError, SetupStore
from transitions.api import When, transition_places

logger = logging.getLogger("WhenBook")
SECTION = "when"
EFFECTS, TRANSITIONS = "effects", "transitions"


def _number(value: Any, limit: int) -> float:
    if type(value) not in (int, float) or not -limit <= value <= limit:
        raise SetupError("This place is not on the map.")
    return value


def check(raw: Any) -> When:
    """The place that a page sent or that a file holds."""
    if not isinstance(raw, dict):
        raise SetupError("This place is not on the map.")
    techno = raw.get("techno")
    return When(_number(raw.get("style", 0), 2), _number(raw.get("moment", 0), 1), None if techno is None else _number(techno, 2))


def as_page(when: When) -> Dict[str, Any]:
    return {"style": when.style, "moment": when.moment, "techno": when.techno}


class WhenBook:
    def __init__(self, setup: SetupStore) -> None:
        self._setup = setup
        self.first: Dict[str, Dict[str, When]] = {EFFECTS: TransitionBridge.effect_places(), TRANSITIONS: transition_places()}
        self._moved = self._read()
        self.version = 0        # grows at each move
        self._put_together()

    def _read(self) -> Dict[str, Dict[str, When]]:
        raw, moved = self._setup.get(SECTION, {}), {}
        for kind in self.first:
            places = raw.get(kind) if isinstance(raw, dict) else None
            moved[kind] = {}
            for name, place in (places.items() if isinstance(places, dict) else ()):
                try:
                    moved[kind][name] = check(place)
                except SetupError:
                    logger.warning("(WB) The place of %s cannot be read: its first one is used.", name)
        return moved

    def _put_together(self) -> None:
        self.effects, self.transitions = ({**self.first[kind], **{n: w for n, w in self._moved[kind].items() if n in self.first[kind]}}
                                          for kind in (EFFECTS, TRANSITIONS))

    def places(self, kind: str) -> Dict[str, When]:
        return self.effects if kind == EFFECTS else self.transitions

    def move(self, kind: Any, name: Any, place: Optional[Dict[str, Any]]) -> When:
        """Keep a new place; None puts the first one back. Raises SetupError, and nothing has changed then."""
        if kind not in self.first or name not in self.first[kind]:
            raise SetupError("This one is not on the map.")
        when, moved = self.first[kind][name] if place is None else check(place), {**self._moved[kind]}
        moved.pop(name, None)
        if when != self.first[kind][name]:
            moved[name] = when
        everything = {**self._moved, kind: moved}
        self._setup.save(SECTION, {k: {n: {f: v for f, v in as_page(w).items() if v is not None} for n, w in places.items()}
                                   for k, places in everything.items()})
        self._moved = everything
        self.version += 1
        self._put_together()
        return when
