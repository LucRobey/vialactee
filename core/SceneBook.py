"""
core/SceneBook.py - Every scene that can be started: those that come with the app and those a person made.

A dictionary {name: place}, as core/PanelCommands.start_storage_place reads it. The places of the app
(core/StoragePlaces.py) come first and are never written. The scenes of a person are kept in the saved
setup, with the combinations and the colour lists they use. Their shape is in core/SceneShape.py.

An entry of the file that cannot be read is left out of the show and stays in the file.
"""
import logging
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from core.SceneShape import check_color_list, check_combination, check_scene
from core.SetupStore import SetupError, SetupStore

logger = logging.getLogger("SceneBook")

SECTIONS: Dict[str, Any] = {        # section: (start of its ids, its check, its name for a person)
    "scenes": ("s", check_scene, "scene"),
    "combinations": ("c", check_combination, "combination"),
    "color_lists": ("l", check_color_list, "color list"),
}
APP = "place:"      # start of the ids of the places that come with the app


@dataclass(frozen=True)
class Scene:
    """A scene made by a person, ready to play."""
    name: str
    shape: Dict[str, Any]


class SceneBook(Dict[str, Any]):
    def __init__(self, setup: SetupStore, places: Dict[str, Any]) -> None:
        super().__init__(places)
        self._setup = setup
        self._places = dict(places)
        self._items: Dict[str, List[Dict[str, Any]]] = {}
        self._read()

    # --- read ------------------------------------------------------------------

    def items_of(self, section: str) -> List[Dict[str, Any]]:
        """What can be used of a section, in order. Not to be changed: use save."""
        return self._items[section]

    def item(self, section: str, item_id: Any) -> Optional[Dict[str, Any]]:
        return next((i for i in self._items[section] if i["id"] == item_id), None)

    def find(self, scene_id: Any) -> Any:
        """The place or scene with this id, None when it is gone."""
        if isinstance(scene_id, str) and scene_id.startswith(APP):
            return self._places.get(scene_id[len(APP):])
        shape = self.item("scenes", scene_id)
        return None if shape is None else self[shape["name"]]

    def id_of(self, name: str) -> str:
        """The id of the scene with this name, "" when there is none."""
        place = self.get(name)
        if place is None:
            return ""
        return place.shape["id"] if isinstance(place, Scene) else APP + name

    def _read(self) -> None:
        for section, (_, check, _) in SECTIONS.items():
            self._items[section] = []
            for raw in self._raw(section):
                try:
                    item = check(raw)
                    if not item["id"] or self.item(section, item["id"]) is not None:
                        raise SetupError("Its id is missing or already used.")
                    self._items[section].append(item)
                except SetupError as exc:
                    logger.warning("(SB) Left out of %s: %s", section, exc)
        self.clear()
        self.update(self._places)
        for shape in self._items["scenes"]:
            if shape["name"] in self:
                logger.warning("(SB) Two scenes are called %s. Only the first can be started.", shape["name"])
            else:
                self[shape["name"]] = Scene(shape["name"], shape)

    def _raw(self, section: str) -> List[Any]:
        value = self._setup.get(section, [])
        return value if isinstance(value, list) else []

    # --- write -----------------------------------------------------------------

    def save(self, section: str, raw: Any, kinds: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
        """Keep a new item, or the next version of one. Returns it as saved, or raises SetupError."""
        letter, check, called = SECTIONS[section]
        item = check(raw, kinds)
        name = item["name"].casefold()
        others = [i["name"] for i in self._items[section] if i["id"] != item["id"]]
        if section == "scenes":
            others += list(self._places)
        if name in (other.casefold() for other in others):
            raise SetupError(f"Another {called} is called {item['name']}. Choose another name.")
        if not item["id"]:
            item.update(id=f"{letter}-{uuid.uuid4().hex[:8]}", version=1)
            self._write(section, lambda items: items + [item])
            return item
        before = self.item(section, item["id"])
        if before is None:
            raise SetupError(f"This {called} was deleted on another screen. Duplicate it to keep yours.")
        if before["version"] != item["version"]:
            raise SetupError(f"Another screen changed this {called} in the meantime. Open it again, then make your change.")
        item["version"] += 1
        self._write(section, lambda items: [item if _id(i) == item["id"] else i for i in items])
        return item

    def delete(self, section: str, item_id: Any) -> Dict[str, Any]:
        """Take an item out, and out of the scenes that use it. Returns it, or raises SetupError."""
        item = self.item(section, item_id)
        if item is None:
            raise SetupError(f"This {SECTIONS[section][2]} is already deleted.")
        field = {"combinations": "combinations", "color_lists": "colors"}.get(section)
        if field is not None and any(item_id in scene[field] for scene in self._items["scenes"]):
            def without(raw: Any) -> Any:
                if not isinstance(raw, dict) or not isinstance(raw.get(field), list) or item_id not in raw[field]:
                    return raw
                return {**raw, field: [i for i in raw[field] if i != item_id]}
            self._write("scenes", lambda scenes: [without(scene) for scene in scenes])
        self._write(section, lambda items: [i for i in items if _id(i) != item_id])
        return item

    def _write(self, section: str, change: Callable[[List[Any]], List[Any]]) -> None:
        self._setup.save(section, change(self._raw(section)))
        self._read()


def _id(raw: Any) -> Any:
    return raw.get("id") if isinstance(raw, dict) else None
