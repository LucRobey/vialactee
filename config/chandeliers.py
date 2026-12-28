"""
config/chandeliers.py - Which chandelier is open, and where its strips are. The one reader of that.

Two chandeliers come with the app: `full` and `small`, in config/segments_*.json. The others, and any
change made to those two, are the section `chandelier` of config/setups/<id>.json, written by the
Chandelier page (docs/contracts/app_contract.md, section 4). A section that cannot be used never stops
the show: the drawing that comes with the app is used instead.

Everybody reads the same thing, the layout: the content of a segments file, {"segs_1": [strip, ...],
"segs_2": ...}, one list for each output in the order of the wire, plus "name" and "zones".
- `start` is the first LED of the wire, and `step` goes to the next one. y grows downward.
- `flip` is true when the wire comes from the top, or from the right. The engine then turns the strip
  over once (core/Mode_master.py), so that every effect sees a standing strip from the floor up.

Light Guard uses this file too: nothing of the engine is imported here.
"""
import copy
import json
import logging
import math
import os
import re
import statistics
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

logger = logging.getLogger("chandeliers")

CONFIG = Path(__file__).resolve().parent
SETUPS = CONFIG / "setups"
BUILT_IN = {"full": "Big chandelier", "small": "Small chandelier"}
FIRST = "full"

MOST_OUTPUTS = 16
MOST_LEDS = 20_000
STANDS = 0.8            # sine of the angle: from about 53 degrees up, a strip stands
CANOPY, MID = 0.25, 0.6     # share of the height, from the top, where a lying strip is

Line = Tuple[float, float, float, float]    # x and y of the first LED, x and y after the last one


class ChandelierError(ValueError):
    """This drawing cannot be used. The text is for the person who draws."""


# ---- which one ---------------------------------------------------------------------------

def is_id(text: Any) -> bool:
    """The id is also the name of a file."""
    return isinstance(text, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", text) is not None


def _json(file: Path) -> Any:
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def open_file() -> Path:
    return SETUPS / "open.txt"


def open_id(usual: Any = None) -> str:
    """The chandelier opened last on this computer, or `usual`, or the one of config/app_config.json."""
    try:
        chosen = open_file().read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        chosen = ""
    if is_id(chosen) and (chosen in BUILT_IN or (SETUPS / f"{chosen}.json").is_file()):
        return chosen
    if usual is None:
        usual = (_json(CONFIG / "app_config.json") or {}).get("hardware_profile")
    return usual if is_id(usual) else FIRST


def ids() -> List[str]:
    """Those that come with the app first."""
    made = sorted((f.stem for f in SETUPS.glob("*.json") if is_id(f.stem) and f.stem not in BUILT_IN),
                  key=lambda name: (len(name), name))
    return [*BUILT_IN, *(name for name in made if saved_section(name) is not None)]


def free_id() -> str:
    """The id of a new one. Never one that was removed: its file may come back."""
    used = [int(found.group(1)) for file in SETUPS.glob("chandelier-*")
            if (found := re.match(r"chandelier-(\d+)\.", file.name))]
    return f"chandelier-{max(used, default=0) + 1}"


def set_aside(profile: str) -> None:
    """It leaves the list. Its files stay beside the others under another name."""
    when = time.strftime("%Y%m%d-%H%M%S")
    for ending in (".before", ".json"):
        file = SETUPS / f"{profile}{ending}"
        if file.exists():
            os.replace(file, file.with_name(f"{file.name}.removed-{when}"))


# ---- the drawing of a person -------------------------------------------------------------

def _name(value: Any, what: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 40:
        raise ChandelierError(f"{what} needs a name of 1 to 40 letters.")
    return value.strip()


def _number(value: Any, low: float, high: float, text: str, whole: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high \
            or (whole and value != int(value)):
        raise ChandelierError(text)
    return int(value) if value == int(value) else round(float(value), 2)


def read_section(raw: Any) -> Dict[str, Any]:
    """The section `chandelier`, checked, with only what it may hold. Raises ChandelierError."""
    if not isinstance(raw, dict) or not isinstance(raw.get("strips"), list) \
            or not isinstance(raw.get("zones", []), list):
        raise ChandelierError("Not understood.")
    strips, taken = [], set()
    for one in raw["strips"]:
        if not isinstance(one, dict):
            raise ChandelierError("Not understood.")
        name = _name(one.get("id"), "Each strip")
        if not re.fullmatch(r"[\w .+-]+", name) or len(name) > 20:
            raise ChandelierError(f"{name}: a strip is named with at most 20 letters, digits and spaces.")
        if name.lower().startswith("segment"):      # the engine takes this word off the names
            raise ChandelierError("The name of a strip cannot start with the word segment.")
        if name.lower() in taken or name.lower() == "all":
            raise ChandelierError(f"Two strips are called {name}." if name.lower() in taken
                                  else "A strip cannot be called all.")
        taken.add(name.lower())
        strips.append({
            "id": name,
            "lamps": _number(one.get("lamps"), 1, 5000, f"{name}: between 1 and 5000 LEDs.", True),
            "x": _number(one.get("x"), -100_000, 100_000, f"{name}: its place is not a number."),
            "y": _number(one.get("y"), -100_000, 100_000, f"{name}: its place is not a number."),
            "angle": _number(one.get("angle"), -360, 360, f"{name}: the angle is between 0 and 359.") % 360,
            "output": _number(one.get("output"), 1, MOST_OUTPUTS,
                              f"{name}: the output is between 1 and {MOST_OUTPUTS}.", True),
        })
    if not strips:
        raise ChandelierError("A chandelier needs at least one strip.")
    if sum(s["lamps"] for s in strips) > MOST_LEDS:
        raise ChandelierError(f"At most {MOST_LEDS} LEDs.")

    zones, known, seen_ids, seen_names = [], {s["id"] for s in strips}, set(), set()
    for one in raw.get("zones", []):
        if not isinstance(one, dict) or not isinstance(one.get("strips"), list):
            raise ChandelierError("Not understood.")
        name, zone_id = _name(one.get("name"), "Each zone"), one.get("id")
        if not isinstance(zone_id, str) or not re.fullmatch(r"z\d{1,6}", zone_id) or zone_id in seen_ids:
            raise ChandelierError("Not understood.")
        if name.lower() in seen_names:
            raise ChandelierError(f"Two zones are called {name}.")
        seen_ids.add(zone_id)
        seen_names.add(name.lower())
        color = one.get("color")
        zones.append({"id": zone_id, "name": name,
                      "color": color if isinstance(color, str) and re.fullmatch(r"#[0-9a-f]{6}", color) else "#999999",
                      "start": one.get("start") is True,
                      "strips": [s["id"] for s in strips if s["id"] in one["strips"] and s["id"] in known]})
    def count(key: str) -> int:
        return raw[key] if type(raw.get(key)) is int and raw[key] >= 0 else 0

    # `version` counts the saves. `zones_made`: the id of a removed zone never names another one.
    made = max([count("zones_made"), *(int(zone["id"][1:]) for zone in zones)])
    return {"name": _name(raw.get("name"), "The chandelier"), "version": count("version"),
            "strips": strips, "zones": zones, "zones_made": made}


def saved_section(profile: str) -> Optional[Dict[str, Any]]:
    """What the Chandelier page saved for this one, or None."""
    for ending in (".json", ".before"):         # .before: what core/SetupStore.py goes back to
        values = _json(SETUPS / f"{profile}{ending}")
        sections = values.get("sections") if isinstance(values, dict) else None
        if not isinstance(sections, dict):
            continue
        if "chandelier" not in sections:
            return None
        try:
            return read_section(sections["chandelier"])
        except ChandelierError as exc:
            logger.error("(CH) The drawing of %s cannot be used: %s", profile, exc)
            return None
    return None


# ---- from the drawing to the layout ------------------------------------------------------

def _tidy(value: float) -> float:
    value = round(value, 6)
    return int(value) if value == int(value) else value


def step_of(angle: float) -> Tuple[float, float]:
    """From one LED to the next one. 0 goes to the right, 90 goes up."""
    turn = math.radians(angle)
    return _tidy(math.cos(turn)), _tidy(-math.sin(turn))


def angle_of(step: Dict[str, float]) -> float:
    return _tidy(round(math.degrees(math.atan2(-step["y"], step["x"])) % 360, 2))


def line_of(strip: Dict[str, Any]) -> Line:
    x, y, size = strip["start"]["x"], strip["start"]["y"], strip["size"]
    return x, y, x + strip["step"]["x"] * size, y + strip["step"]["y"] * size


def stands(line: Line) -> bool:
    across, down = abs(line[2] - line[0]), abs(line[3] - line[1])
    return down > STANDS * math.hypot(across, down)


def tags_of(lines: Dict[str, Line]) -> Dict[str, Tuple[str, ...]]:
    """What each strip is, from the positions only: high or low, left or right, outer or inner."""
    middle = {k: (a + c) / 2 for k, (a, b, c, d) in lines.items()}
    cut = statistics.median(middle.values())
    top = min(min(b, d) for a, b, c, d in lines.values())
    height = max(max(b, d) for a, b, c, d in lines.values()) - top
    tags = {}
    standing = sorted((k for k in lines if stands(lines[k])), key=middle.get)
    for k, (a, b, c, d) in lines.items():
        found = ["half:left" if middle[k] < cut else "half:right"]
        if k in standing:
            found.append("pos:outer" if k in (standing[0], standing[-1]) else "pos:inner")
        else:
            share = ((b + d) / 2 - top) / max(1.0, height)
            found.insert(0, "tier:canopy" if share < CANOPY else "tier:mid" if share < MID else "tier:low")
        tags[k] = tuple(found)
    return tags


def layout_of(section: Dict[str, Any]) -> Dict[str, Any]:
    """The layout of a checked section. The whole drawing is moved to start at 0, 0."""
    ends = {}
    for strip in section["strips"]:
        dx, dy = step_of(strip["angle"])
        ends[strip["id"]] = (strip["x"], strip["y"], strip["x"] + dx * strip["lamps"], strip["y"] + dy * strip["lamps"])
    left = min(min(a, c) for a, b, c, d in ends.values())
    top = min(min(b, d) for a, b, c, d in ends.values())
    tags = tags_of(ends)
    layout: Dict[str, Any] = {"name": section["name"], "zones": copy.deepcopy(section["zones"])}
    order = 0
    for output in range(1, max(s["output"] for s in section["strips"]) + 1):
        layout[f"segs_{output}"] = []
        for strip in (s for s in section["strips"] if s["output"] == output):
            dx, dy = step_of(strip["angle"])
            up = stands(ends[strip["id"]])
            layout[f"segs_{output}"].append({
                "id": strip["id"], "name": f"Segment {strip['id']}", "size": strip["lamps"], "order": order,
                "orientation": "vertical" if up else "horizontal", "tags": list(tags[strip["id"]]),
                "start": {"x": _tidy(strip["x"] - left), "y": _tidy(strip["y"] - top)},
                "step": {"x": dx, "y": dy}, "flip": dy > 0 if up else dx < 0})
            order += 1
    return layout


def section_of(layout: Dict[str, Any], name: str) -> Dict[str, Any]:
    """The opposite of `layout_of`, to change a drawing that comes with the app."""
    return {"name": layout.get("name", name), "zones": copy.deepcopy(layout.get("zones", [])),
            "strips": [{"id": s["id"], "lamps": s["size"], "x": s["start"]["x"], "y": s["start"]["y"],
                        "angle": angle_of(s["step"]), "output": output} for output, s in strips_of(layout)]}


def strips_of(layout: Dict[str, Any]) -> Iterator[Tuple[int, Dict[str, Any]]]:
    """(output, strip), in the order of the wires."""
    output = 1
    while f"segs_{output}" in layout:
        for strip in layout[f"segs_{output}"]:
            yield output, strip
        output += 1


def outputs_of(layout: Dict[str, Any]) -> List[int]:
    """LEDs on each output."""
    sizes: List[int] = []
    while f"segs_{len(sizes) + 1}" in layout:
        sizes.append(sum(strip["size"] for strip in layout[f"segs_{len(sizes) + 1}"]))
    return sizes


def original(profile: str) -> Dict[str, Any]:
    """The drawing that comes with the app, whatever was changed since."""
    name = profile if profile in BUILT_IN else FIRST
    with open(CONFIG / f"segments_{name}.json", "r", encoding="utf-8") as file:
        return json.load(file)


def stamp(infos: Any = None) -> Tuple[Any, ...]:
    """Changes when `load_layout(infos)` would give something else. Reads no file, only their dates."""
    profile = open_id() if infos is None else infos.get("hardware_profile", FIRST)
    dates = []
    for name in (f"{profile}.json", f"{profile}.before"):
        try:
            facts = (SETUPS / name).stat()
            dates.append((facts.st_mtime_ns, facts.st_size))
        except (OSError, ValueError):
            dates.append(None)
    return (profile, str(SETUPS), *dates)


def load_layout(infos: Any = None) -> Dict[str, Any]:
    """The layout of `infos["hardware_profile"]`, or of the open chandelier when infos is None."""
    profile = open_id() if infos is None else infos.get("hardware_profile", FIRST)
    section = saved_section(profile) if is_id(profile) else None
    if section is None:
        return original(profile)
    if is_original(profile, section["strips"]):     # only its name or its zones were changed
        return {**original(profile), "name": section["name"], "zones": section["zones"]}
    return layout_of(section)


def is_original(profile: str, strips: List[Dict[str, Any]]) -> bool:
    return profile in BUILT_IN and strips == read_section(section_of(original(profile), profile))["strips"]


def path_of(strip: Dict[str, Any]) -> List[List[float]]:
    """The place of each LED as the effects see them: from the floor up, or from the left."""
    x, y, dx, dy = strip["start"]["x"], strip["start"]["y"], strip["step"]["x"], strip["step"]["y"]
    path = [[x + i * dx, y + i * dy] for i in range(int(strip.get("length", strip["size"])))]
    return path[::-1] if strip.get("flip") else path


# ---- which strips the draw may keep together ----------------------------------------------

def coherence_zones(layout: Dict[str, Any]) -> Dict[str, Any]:
    """The `zones` of config/coherence_full.json for any chandelier: standing and lying strips."""
    strips = [strip for _, strip in strips_of(layout)]

    def tagged(members: List[Dict[str, Any]], *tags: str) -> List[List[str]]:
        found = [[s["id"] for s in members if tag in s["tags"]] for tag in tags]
        return [group for group in found if group]

    zones = {}
    for zone, orientation, whole, ways in (
            ("pillars", "vertical", 3, (("halves", ("half:left", "half:right")), ("inner", ("pos:inner", "pos:outer")))),
            ("horizontals", "horizontal", 1, (("tiers", ("tier:canopy", "tier:mid", "tier:low")),
                                              ("halves", ("half:left", "half:right"))))):
        members = [s for s in strips if s["orientation"] == orientation]
        if not members:
            continue
        groupings = [{"id": f"{zone}-all", "weight": whole, "groups": [[s["id"] for s in members]]}]
        for name, tags in ways:
            groups = tagged(members, *tags)
            if len(groups) > 1:
                groupings.append({"id": f"{zone}-{name}", "weight": 2, "groups": groups})
        zones[zone] = {"segments": [s["id"] for s in members], "groupings": groupings}
    return zones


def fit_coherence(policy: Dict[str, Any], infos: Any) -> Dict[str, Any]:
    """The policy file as it is for a drawing that comes with the app, or made to fit another one."""
    profile = infos.get("hardware_profile", FIRST) if isinstance(infos, dict) else None
    section = saved_section(profile) if is_id(profile) else None
    if section is None or is_original(profile, section["strips"]):
        return policy
    layout = layout_of(section)
    zones = coherence_zones(layout)
    kinds = {f"orientation:{strip['orientation']}" for _, strip in strips_of(layout)}
    rules = [rule for rule in policy["rules"] if rule.get("enabled", True)
             and all(p.get("at") in {None, *kinds, *zones} for p in rule["when"])]
    return {**policy, "zones": zones, "rules": rules}


def save_open(profile: str) -> None:
    """This one opens from now on. All or nothing."""
    SETUPS.mkdir(parents=True, exist_ok=True)
    new = SETUPS / "open.new"
    new.write_text(profile, encoding="utf-8")
    os.replace(new, open_file())
