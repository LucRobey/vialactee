"""
core/SceneShape.py - What a scene, a combination and a colour list may hold (docs/contracts/app_contract.md, section 5).

Each check_... function takes what a page sent or what a file holds, and gives it back complete: a field
that is missing gets its usual value. It raises SetupError with a sentence for a person.
"""
import re
from typing import Any, Callable, Dict, List, Optional

from core.EffectGuard import OFF
from core.SceneGroups import REST
from core.SetupStore import SetupError
from transitions.api import AVAILABLE_TRANSITIONS

CHANCES = ("rarely", "normal", "often")
VERDICTS = ("never", "rarely", "often", "always")
TWICE = ("yes", "rarely", "never")
SHARES = {"mix": 60, "room": 40, "saved": 0}
CUT = [3, 2, 2, 1]
TRANSITIONS = tuple(t for t in AVAILABLE_TRANSITIONS if t != "AUTO")
NUMBERS = {     # field: (smallest, largest, usual, whole number)
    "every": (5, 600, 80, True), "max_effects": (1, 8, 3, True), "one_zone": (0, 100, 30, True),
    "lead": (0, 3, 1.55, False), "memory": (0, 20, 9, True), "repeat": (0, 6, 3.8, False), "free": (0, 50, 8, True),
}
LONGEST_NAME = 60
SUBJECT = re.compile(r"x:.+|form:\w+|lead:\w+|party|calm")


def _wrong(what: str) -> SetupError:
    return SetupError(f"This cannot be saved: {what}.")


def _object(raw: Any, what: str) -> Dict[str, Any]:
    if not isinstance(raw, dict):
        raise _wrong(f"{what} is not understood")
    return raw


def _list(raw: Any, what: str, each: Callable[[Any], bool] = lambda item: isinstance(item, str) and bool(item)) -> List[Any]:
    if not isinstance(raw, list) or not all(each(item) for item in raw):
        raise _wrong(f"{what} is not understood")
    return list(raw)


def _choice(value: Any, choices: Any, what: str) -> str:
    if value not in choices:
        raise _wrong(f"{what} is not understood")
    return value


def _number(value: Any, smallest: float, largest: float, what: str, whole: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not smallest <= value <= largest:
        raise SetupError(f"{what} goes from {smallest} to {largest}.")
    return int(round(value)) if whole else float(value)


def _switch(raw: Dict[str, Any], key: str) -> bool:
    return _choice(raw.get(key, False), (True, False), key)


def _head(raw: Dict[str, Any], what: str) -> Dict[str, Any]:
    """The name, and the id and version when it was saved before."""
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise SetupError(f"Give the {what} a name.")
    name = " ".join(name.split())
    if len(name) > LONGEST_NAME:
        raise SetupError(f"This name is too long: {LONGEST_NAME} letters at most.")
    item, version = raw.get("id") or "", raw.get("version", 0)
    if not isinstance(item, str) or isinstance(version, bool) or not isinstance(version, int):
        raise _wrong("its id is not understood")
    return {"id": item, "version": version, "name": name}


def _zone(raw: Any) -> Dict[str, Any]:
    raw = _object(raw, "a zone")
    group, lock = raw.get("group"), raw.get("lock")
    if not isinstance(group, str) or not group or not (lock is None or isinstance(lock, str) and lock):
        raise _wrong("a zone is not understood")
    cut = _list(raw.get("cut", CUT), "the cut of a zone", lambda w: type(w) is int and 0 <= w <= 5)
    if len(cut) != 4 or not any(cut):
        raise SetupError("One way of cutting a zone must stay above 0.")
    return {"group": group, "lock": lock, "cut": cut}


def check_scene(raw: Any, kinds: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
    """`kinds` is {effect: whether it is a room effect}, given when a person saves: a lock is then checked."""
    raw = _object(raw, "the scene")
    scene = _head(raw, "scene")
    zones = [_zone(z) for z in _list(raw.get("zones", [{"group": REST}]), "the list of zones", lambda z: True)]
    names = [z["group"] for z in zones]
    if len(set(names)) != len(names):
        raise SetupError("The same zone is there twice.")
    if REST in names:
        zones.append(zones.pop(names.index(REST)))
    else:
        zones.append(_zone({"group": REST}))
    scene["zones"] = zones
    for key in ("strip_effects", "room_effects"):       # one that this program does not have is ignored by the draw
        effects = _object(raw.get(key, {}), "the list of effects")
        for name, chance in effects.items():
            _choice(chance, CHANCES, f"the chance of {name}")
        scene[key] = dict(effects)
    if kinds is not None:
        for zone in zones:
            if zone["lock"] not in (None, OFF) and kinds.get(zone["lock"]) is not False:
                raise SetupError(f"{zone['lock']} cannot be locked on a zone.")
    refused = _object(raw.get("refused", {}), "the list of refused effects")
    scene["refused"] = {name: _list(where, "the list of refused effects") for name, where in refused.items() if where}
    scene["combinations"] = list(dict.fromkeys(_list(raw.get("combinations", []), "the list of combinations")))
    shares = _object(raw.get("shares", SHARES), "the shares")
    scene["shares"] = {k: _number(shares.get(k, 0), 0, 100, "A share", True) for k in SHARES}
    scene["colors"] = list(dict.fromkeys(_list(raw.get("colors", []), "the list of colors")))
    for key, (smallest, largest, usual, whole) in NUMBERS.items():
        what = "The time between two changes" if key == "every" else key.replace("_", " ").capitalize()
        scene[key] = _number(raw.get(key, usual), smallest, largest, what, whole)
    for key in ("on_drop", "on_section", "no_flash"):
        scene[key] = _switch(raw, key)
    scene["fades"] = [f for f in _list(raw.get("fades", []), "the list of transitions") if f in TRANSITIONS]
    settings = _object(raw.get("settings", {}), "the settings of the effects")
    scene["settings"] = {name: dict(_object(values, "a setting")) for name, values in settings.items() if values}
    return scene


def _subject(value: Any) -> str:
    if not isinstance(value, str) or not SUBJECT.fullmatch(value):
        raise SetupError("Choose the two effects of each rule.")
    return value


def _rule(raw: Any) -> Dict[str, Any]:
    raw = _object(raw, "a rule")
    where = {key: raw.get(key) or "" for key in ("a_on", "b_on")}
    if not all(isinstance(group, str) for group in where.values()):
        raise _wrong("the zone of a rule is not understood")
    return {"a": _subject(raw.get("a")), "a_on": where["a_on"],
            "verdict": _choice(raw.get("verdict"), VERDICTS, "a rule"),
            "b": _subject(raw.get("b")), "b_on": where["b_on"],
            "when": _choice(raw.get("when", "same"), ("same", "next"), "a rule")}


def check_combination(raw: Any, kinds: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
    raw = _object(raw, "the combination")
    kind = _choice(raw.get("kind"), ("look", "rules"), "the combination")
    made = {**_head(raw, "combination"), "kind": kind}
    if kind == "rules":
        made["rules"] = [_rule(r) for r in _list(raw.get("rules", []), "the list of rules", lambda r: True)]
        made["twice"] = _choice(raw.get("twice", "yes"), TWICE, "the same effect on two zones")
        made["must"] = _subject(raw["must"]) if raw.get("must") else ""
        return made
    made["parts"] = []
    for part in _list(raw.get("parts", []), "the saved look", lambda p: isinstance(p, dict)):
        group, effect = part.get("group"), part.get("effect")
        if not isinstance(group, str) or not group or not isinstance(effect, str) or not effect:
            raise SetupError("Choose the effect of each zone.")
        if kinds is not None and effect != OFF and kinds.get(effect) is not False:
            raise SetupError(f"{effect} cannot be in a saved look: it is not a strip effect.")
        made["parts"].append({"group": group, "effect": effect})
    if all(part["effect"] == OFF for part in made["parts"]):
        raise SetupError("This saved look would be dark. Choose at least one effect.")
    return made


def check_color_list(raw: Any, kinds: Any = None) -> Dict[str, Any]:
    raw = _object(raw, "the color list")
    made = _head(raw, "color list")
    colors = _list(raw.get("colors"), "the colors",
                   lambda c: isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) is not None)
    if len(colors) != 4:
        raise SetupError("A color list has 4 colors.")
    made["colors"] = [c.lower() for c in colors]
    return made


def rgb(colors: List[str]) -> List[List[int]]:
    return [[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in colors]
