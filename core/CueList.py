"""
core/CueList.py - Cue Lists: the scenes of an evening, one after the other.

It runs here and not in a page, so closing the page does not stop the evening. Nothing moves before a
person presses Run. A cue with a duration goes on to the next one by itself; a cue without waits for Go.
A person who takes the lights pauses the list, and Resume brings it back to its cue.

- parse_list: checks one list, as docs/contracts/app_contract.md (section 6) describes it.
- CueList:    the saved lists, and the one that runs.
"""
import copy
import logging
import secrets
import time
from typing import Any, Dict, List, Optional

from core.Decks import FADES, LONGEST_FADE_S, SMOOTH
from core.SetupStore import SetupError

logger = logging.getLogger("CueList")

SECTION = "cue_lists"
LONGEST_CUE_S = 24 * 3600
LONGEST_NAME = 60
MOST_CUES = 500
MOST_LISTS = 100
HELD_NEWS_S = 3.0       # Light Guard tells it twice a second: older news says nothing about now
MIN_LEFT_S = 5.0        # after a crash the cue is seen again, even if it was about to end
GO_AGAIN_S = 1.0        # a second press on Go this soon is a double click, not a wish for the cue after
OF_THE_APP = "place:"   # id of a scene that comes with the app: this, then its name


def scene_name(mode_master: Any, scene: str) -> Optional[str]:
    """The name under which `_storage_places` holds this scene, or None when it is gone."""
    places = mode_master._storage_places
    if hasattr(places, "find"):         # the SceneBook of the Scene Builder: also the scenes made by a person
        place = places.find(scene)
        return place.name if place else None
    name = scene.removeprefix(OF_THE_APP)
    return name if scene.startswith(OF_THE_APP) and name in places else None


def _number(value: Any, highest: float, what: str) -> float:
    if type(value) not in (int, float) or not 0 <= value <= highest:
        raise SetupError(f"{what} must be between 0 and {highest:g} seconds.")
    return round(float(value), 1)


def _identity(value: Any, letter: str) -> str:
    good = isinstance(value, str) and 3 <= len(value) <= 40 and value.startswith(letter + "-")
    return value if good else f"{letter}-{secrets.token_hex(4)}"


def parse_list(raw: Any) -> Dict[str, Any]:
    """The list as it is kept. Raises SetupError, for a person."""
    if not isinstance(raw, dict) or not isinstance(raw.get("cues"), list):
        raise SetupError("This is not a Cue List.")
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise SetupError("Give the Cue List a name.")
    if len(raw["cues"]) > MOST_CUES:
        raise SetupError(f"A Cue List holds {MOST_CUES} cues at most.")
    cues, seen = [], set()
    for number, cue in enumerate(raw["cues"], start=1):
        if not isinstance(cue, dict) or not isinstance(cue.get("scene"), str) or not cue["scene"]:
            raise SetupError(f"Cue {number} has no scene.")
        if cue.get("fade", SMOOTH) not in FADES:
            raise SetupError(f"Cue {number}: this fade does not exist.")
        identity = _identity(cue.get("id"), "q")
        if identity in seen:
            identity = _identity(None, "q")
        seen.add(identity)
        cues.append({"id": identity, "scene": cue["scene"], "fade": cue.get("fade", SMOOTH),
                     "duration": _number(cue.get("duration", 0), LONGEST_CUE_S, f"Cue {number}: the duration"),
                     "time": _number(cue.get("time", 2), LONGEST_FADE_S, f"Cue {number}: the fade time")})
    version = raw.get("version", 0)
    return {"id": _identity(raw.get("id"), "u"), "version": version if type(version) is int else 0,
            "name": name.strip()[:LONGEST_NAME], "loop": raw.get("loop", True) is True, "cues": cues}


class CueList:
    def __init__(self, mode_master: Any) -> None:
        self._mode_master = mode_master
        self._decks = mode_master.decks
        self.lists: List[Dict[str, Any]] = self._read()
        self.changes = 0                    # counts the saves: a page reads the lists again when it moves
        self._list = ""                     # id of the list that runs, or that Run takes
        self._cue = ""                      # id of the cue that plays, "" before the first one
        self._index = 0                     # its place, to know where to go on if it is deleted
        self.running = False
        self.paused = False                 # was running: Resume brings it back
        self._elapsed = 0.0
        self._began = 0.0                   # the same as a time of day, for the show memory
        self._ready = ""                    # the coming cue that was put on the free deck
        self._since_go = GO_AGAIN_S
        self._held_until = 0.0
        self.note = ""                      # what happened by itself: a cue skipped, the end of the list

    # ---- the saved lists ----

    def _read(self) -> List[Dict[str, Any]]:
        lists, seen = [], set()
        raw = self._mode_master.setup.get(SECTION, [])
        for entry in raw if isinstance(raw, list) else []:
            try:
                one = parse_list(entry)
            except SetupError as exc:       # never stops the show
                logger.error("(CL) A saved Cue List is left out: %s", exc)
                continue
            if one["id"] not in seen:
                seen.add(one["id"])
                lists.append(one)
        return lists

    def find(self, identity: Any) -> Optional[Dict[str, Any]]:
        return next((one for one in self.lists if one["id"] == identity), None)

    def save(self, raw: Any) -> Dict[str, Any]:
        """Keep a new list, or a new version of one. Raises SetupError."""
        one = parse_list(raw)
        before = self.find(one["id"])
        if one["version"] != (before["version"] if before else 0):
            raise SetupError("Another screen changed this Cue List in the meantime. Look at it again, then change it.")
        if before is None and len(self.lists) >= MOST_LISTS:
            raise SetupError(f"There can be {MOST_LISTS} Cue Lists at most.")
        if any(other["name"] == one["name"] for other in self.lists if other is not before):
            raise SetupError(f"Another Cue List is called {one['name']}.")
        one["version"] += 1
        self._keep([one if other is before else other for other in self.lists] + ([] if before else [one]))
        return copy.deepcopy(one)

    def delete(self, identity: Any) -> None:
        one = self.find(identity)
        if one is None:
            raise SetupError("This Cue List is already gone.")
        if one["id"] == self._list and self.running:
            raise SetupError("This Cue List is running. Pause it first.")
        self._keep([other for other in self.lists if other is not one])
        if one["id"] == self._list:
            self._list = self._cue = ""
            self.paused = False

    def _keep(self, lists: List[Dict[str, Any]]) -> None:
        self._mode_master.setup.save(SECTION, lists)
        self.lists = lists
        self.changes += 1
        self._ready = ""

    # ---- where the evening is ----

    @property
    def current_list(self) -> Optional[Dict[str, Any]]:
        return self.find(self._list) or (self.lists[0] if self.lists else None)

    def _cues(self) -> List[Dict[str, Any]]:
        one = self.current_list
        return one["cues"] if one else []

    def _place(self) -> int:
        """Where the current cue is now. If it was deleted, just before the one that took its place."""
        for index, cue in enumerate(self._cues()):
            if cue["id"] == self._cue:
                self._index = index
                return index
        return self._index - 1

    def _now(self) -> Optional[Dict[str, Any]]:
        return next((cue for cue in self._cues() if cue["id"] == self._cue), None) if self._cue else None

    def _next_index(self, start: int, step: int = 1) -> Optional[int]:
        """The first cue from here whose scene still exists. None at the end of a list without Loop."""
        cues, one = self._cues(), self.current_list
        for _ in range(len(cues)):
            if not 0 <= start < len(cues):
                if not one["loop"]:
                    return None
                start %= len(cues)
            if scene_name(self._mode_master, cues[start]["scene"]):
                return start
            start += step
        return None

    # ---- the buttons ----

    def run(self, identity: Any = None, cue: Any = None) -> str:
        """Run a list: from a cue, from where it was, or from its first cue. Returns "" or why not."""
        one = self.find(identity) if identity is not None else self.current_list
        if one is None:
            return "There is no Cue List yet. Make one first." if identity is None else "This Cue List is gone."
        if not one["cues"]:
            return "This Cue List is empty. Add a cue first."
        if cue is not None and all(cue != other["id"] for other in one["cues"]):
            return "This cue is gone."
        if one["id"] != self._list:
            self._list, self._cue, self._index, self._elapsed = one["id"], "", 0, 0.0
        if cue is not None:
            return self._start([other["id"] for other in one["cues"]].index(cue), run=True)
        playing = self._now()
        if playing is None:
            return self._start(self._index if self._index < len(one["cues"]) else 0, run=True)
        problem = self._show(playing)
        if problem:
            return self._start(self._place() + 1, run=True)
        self.running, self.paused, self.note = True, False, ""
        return ""

    def pause(self) -> None:
        """The clock of the cue stops, and nothing moves on until Resume."""
        if self.running:
            self.running, self.paused, self._ready = False, True, ""

    def go(self) -> str:
        """The next cue now, or the first one. A list that does not run is not started: only its cue changes."""
        if self._since_go < GO_AGAIN_S:
            return ""
        self._since_go = 0.0
        return self._move(1)

    def back(self) -> str:
        return self._move(-1)

    def _move(self, step: int) -> str:
        if not self._cues():
            return "This Cue List is empty. Add a cue first."
        if not self._cue:
            return self._start(0) if step > 0 else "This is the first cue."
        place = self._place()
        if self._now() is None and step < 0:    # it was deleted: `place` is already the one before
            step = 0
        if place + step < 0 and not self.current_list["loop"]:
            return "This is the first cue."
        return self._start(place + step, step or -1)

    def _start(self, index: int, step: int = 1, late: float = 0.0, run: bool = False) -> str:
        cues = self._cues()
        self._list = self.current_list["id"]
        skipped = ""
        for _ in range(len(cues)):
            found = self._next_index(index, step)
            if found is None:
                break
            if found != index % len(cues):
                skipped = "A cue was skipped: its scene was deleted. "
            problem = self._show(cues[found])
            if not problem:
                self._cue, self._index, self._elapsed = cues[found]["id"], found, late
                self._ready, self.note = "", skipped.strip()
                if run:
                    self.running, self.paused = True, False
                return ""
            skipped = f"Cue {found + 1} was skipped: {problem} "
            logger.warning("(CL) %s", skipped)
            index = found + step
        self.running = self.paused = False
        self._cue, self._index, self._elapsed = "", 0, 0.0      # Run starts the evening again from its first cue
        self.note = f"{skipped}{'End of the Cue List.' if skipped or not self.current_list['loop'] else 'No cue of this list can play.'}"
        return self.note

    def _show(self, cue: Dict[str, Any]) -> str:
        name = scene_name(self._mode_master, cue["scene"])
        if name is None:
            return "its scene was deleted."
        return self._decks.play(name, cue["fade"], cue["time"])

    # ---- by itself ----

    def pause_by_hand(self) -> None:
        """A person took the lights."""
        self.pause()

    def play_by_hand(self, scene: Any) -> str:
        """A person starts a scene by its name: it fades in as the desk says. Returns "" or why not."""
        if not isinstance(scene, str):
            return "Which scene?"
        fade = self._decks.saved_fade()
        already = self._decks.live._storage_place == scene
        problem = self._decks.play(scene, fade["fade"], fade["time"])
        if not problem and not already:
            self.pause()
        return problem

    def other_deck_came_in(self) -> None:
        """
        A person brought the other deck on stage. If it held the coming cue, that cue has started.
        Anything else pauses the list.
        """
        if not self.running:
            return
        coming = self._next_index(self._place() + 1)
        cue = self._cues()[coming] if coming is not None else None
        if cue is None or scene_name(self._mode_master, cue["scene"]) != self._decks.live._storage_place:
            self.pause()
            return
        self._cue, self._index, self._elapsed, self._ready = cue["id"], coming, 0.0, ""

    def hold(self, held: bool) -> None:
        """Light Guard says whether the show is hidden by Blackout or Plain light: the clock waits then."""
        self._held_until = time.monotonic() + HELD_NEWS_S if held else 0.0

    @property
    def held(self) -> bool:
        return time.monotonic() < self._held_until

    def advance(self, dt: float) -> None:
        """Once per frame."""
        self._since_go += dt
        if not self.running:
            return
        cue = self._now()
        if cue is None:                     # deleted while it played: on to the one that took its place
            if not self._cues():
                self.running, self.note = False, "This Cue List is empty now."
            elif not self._start(self._place() + 1):
                self.note = f"The cue that played was deleted. {self.note}".strip()
            return
        if not self.held:
            self._elapsed += dt
        if cue["duration"] and self._elapsed >= cue["duration"]:
            self._start(self._place() + 1, late=min(self._elapsed - cue["duration"], 1.0))
        elif self._ready != cue["id"] and self._decks.at_rest:
            self._ready = cue["id"]
            self._prepare()

    def _prepare(self) -> None:
        """Put the coming cue on the free deck, so that its look is seen before it goes on stage."""
        coming = self._next_index(self._place() + 1)
        name = scene_name(self._mode_master, self._cues()[coming]["scene"]) if coming is not None else None
        if name and name not in (deck._storage_place for deck in self._decks):
            self._decks.hidden.load(name)

    # ---- what the page and the show memory read ----

    def state(self) -> Dict[str, Any]:
        """Small: read twice a second."""
        one, cue = self.current_list, self._now()
        left = None
        if cue and cue["duration"]:
            left = max(0.0, round(cue["duration"] - self._elapsed, 1))
        return {"list": one["id"] if one else None, "name": one["name"] if one else "",
                "cue": cue["id"] if cue else None, "number": self._place() + 1 if cue else 0,
                "count": len(self._cues()), "scene": scene_name(self._mode_master, cue["scene"]) if cue else None,
                "running": self.running, "paused": self.paused, "waits": self.running and left is None,
                "left": left, "held": self.held, "note": self.note, "changes": self.changes}

    def memory(self) -> Dict[str, Any]:
        """For core/ShowKeeper.py. While a cue plays, nothing here changes, so that nothing is written."""
        values: Dict[str, Any] = {"list": self._list, "cue": self._cue, "index": self._index,
                                  "running": self.running, "paused": self.paused}
        if self.running and not self.held:
            began = time.time() - self._elapsed
            if abs(began - self._began) > 1.0:
                self._began = began
            values["began"] = self._began
        else:
            values["elapsed"] = round(self._elapsed)
        return values

    def put_back(self, values: Any) -> None:
        """After a restart: the same cue, on the same clock."""
        if not isinstance(values, dict) or self.find(values.get("list")) is None:
            return
        self._list, self._cue = values["list"], values.get("cue") or ""
        index, began, elapsed = values.get("index"), values.get("began"), values.get("elapsed")
        self._index = index if type(index) is int and index >= 0 else 0
        self.running, self.paused = values.get("running") is True, values.get("paused") is True
        cue = self._now()
        if type(began) in (int, float):
            self._elapsed = max(0.0, time.time() - began)
        elif type(elapsed) in (int, float):
            self._elapsed = max(0.0, float(elapsed))
        if cue is None:
            return
        if cue["duration"]:
            self._elapsed = min(self._elapsed, max(0.0, cue["duration"] - MIN_LEFT_S))
        if self.running:
            self._show(cue)                 # nothing to do when the decks came back on it
