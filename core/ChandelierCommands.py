"""
core/ChandelierCommands.py - What the Chandelier page can ask (page "app" of core/CommandRouter.py).

It draws strips, makes zones, and goes from one chandelier to another. The drawing is checked and read by
config/chandeliers.py; its shape is in docs/contracts/app_contract.md, section 6.

A change of the zones or of the name is used at once. Another chandelier, or other strips, need other
segments: the engine then starts itself again, and Light Guard, which looks at the same files, follows.
"""
from typing import Any, Dict, List

from config import chandeliers
from config.chandeliers import ChandelierError
from core.CommandRouter import router
from core.SceneCommands import refresh_scenes
from core.SetupStore import SetupError, SetupStore

# Zones that the positions suggest: name, tag of the strips, colour.
KINDS = (
    ("Standing", "orientation:vertical", "#22b8e6"), ("Top", "tier:canopy", "#ff8c00"),
    ("Middle", "tier:mid", "#b482ff"), ("Low", "tier:low", "#ff5fa2"),
    ("Lying", "orientation:horizontal", "#d8a657"), ("Left", "half:left", "#5fd38d"),
    ("Right", "half:right", "#7aa2ff"), ("Outer", "pos:outer", "#e6ff00"), ("Inner", "pos:inner", "#00c8b4"),
)
CHOSEN_AT_START = "This chandelier was chosen with --profile when Light Guard was started. Start it without --profile."


def example() -> List[Dict[str, Any]]:
    """An invented chandelier, the same on both sides: a double stem, three tiers and hanging tubes."""
    strips = []
    for output, side in ((1, -1), (2, 1)):
        for name, lamps, x, y in (("T", 30, 0, 30), ("M", 98, 0, 100), ("B", 48, 0, 170)):
            strips.append((f"{name}{output}", lamps, 218 + side * x, y, 180 if side < 0 else 0, output))
        for place, (lamps, x, y) in enumerate(((80, 150, 112), (80, 98, 182), (75, 48, 247))):
            strips.append((f"S{place + 1 if side < 0 else 6 - place}", lamps, 218 + side * x, y, 90, output))
        strips.append((f"C{output}", 138, 218 + side * 9, 170, 90, output))
    return [dict(zip(("id", "lamps", "x", "y", "angle", "output"), strip)) for strip in strips]


def one_strip() -> List[Dict[str, Any]]:
    return [{"id": "strip 1", "lamps": 60, "x": 0, "y": 0, "angle": 0, "output": 1}]


def suggested_zones(section: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Zones that the positions suggest, without those that exist and without the whole chandelier."""
    strips = [strip for _, strip in chandeliers.strips_of(chandeliers.layout_of(section))]
    seen = [set(zone["strips"]) for zone in section["zones"]] + [{strip["id"] for strip in strips}]
    found = []
    for name, tag, color in KINDS:
        members = [s["id"] for s in strips if tag in (*s["tags"], f"orientation:{s['orientation']}")]
        if members and set(members) not in seen:
            seen.append(set(members))
            found.append({"name": name, "color": color, "strips": members})
    return found


def section_of(profile: str) -> Dict[str, Any]:
    """The drawing of this chandelier as a person can change it."""
    saved = chandeliers.saved_section(profile)
    if saved is None:
        saved = chandeliers.section_of(chandeliers.original(profile), chandeliers.BUILT_IN.get(profile, "Chandelier"))
    return chandeliers.read_section(saved)


def _summary(profile: str, now: str) -> Dict[str, Any]:
    layout = chandeliers.load_layout({"hardware_profile": profile})
    strips = [strip for _, strip in chandeliers.strips_of(layout)]
    return {"id": profile, "name": layout.get("name", profile), "open": profile == now,
            "comes_with_app": profile in chandeliers.BUILT_IN, "zones": len(layout.get("zones", [])),
            "lamps": sum(strip["size"] for strip in strips),
            "lines": [[round(value, 1) for value in chandeliers.line_of(strip)] for strip in strips]}


async def _open(mm: Any, profile: str) -> Dict[str, Any]:
    try:
        chandeliers.save_open(profile)
    except OSError:
        return _refused("The computer could not write this. Is the disk full?")
    return await _restart(mm)


async def _restart(mm: Any) -> Dict[str, Any]:
    """As the restart button does. Light Guard does not count it as a stop."""
    result = await router.dispatch(mm, {"page": "system", "action": "restart_python_loop", "payload": {}})
    if not result.get("applied"):
        return _refused("Saved, but the engine is not ready to start again. Press R in the Light Guard window.")
    return {"applied": True, "restart": True}


def _refused(message: str) -> Dict[str, Any]:
    return {"applied": False, "message": message}


def _strips(layout: Dict[str, Any]) -> List[Any]:
    return [(output, {key: strip.get(key) for key in ("id", "size", "start", "step")})
            for output, strip in chandeliers.strips_of(layout)]


@router.register("app", "chandelier")
async def _handle_chandelier(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """The open one, and the list of all."""
    profile = mm.hardware_profile
    section = section_of(profile)
    original = None
    if profile in chandeliers.BUILT_IN:
        original = chandeliers.section_of(chandeliers.original(profile), "")["strips"]
    return {"applied": True, "id": profile, "chandelier": section, "suggested": suggested_zones(section),
            "original": original, "list": [_summary(one, profile) for one in chandeliers.ids()]}


@router.register("app", "chandelier_check")
async def _handle_check(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Can this drawing be used, and which zones does it suggest? Saves nothing."""
    try:
        section = chandeliers.read_section(payload)
    except ChandelierError as exc:
        return {"applied": True, "why_not": str(exc), "suggested": []}
    return {"applied": True, "why_not": "", "suggested": suggested_zones(section)}


@router.register("app", "chandelier_save")
async def _handle_save(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """{"id", "chandelier"}: a drawing made from the version that is saved now."""
    profile = mm.hardware_profile
    if payload.get("id") != profile:
        return _refused("Another chandelier is open now. Look at it again.")
    try:
        section = chandeliers.read_section(payload.get("chandelier"))
        before = section_of(profile)
        if section["version"] != before["version"]:
            return _refused("Another screen changed this chandelier in the meantime. Look at it again, then save.")
        section["version"] += 1
        section["zones_made"] = max(section["zones_made"], before["zones_made"])
        mm.setup.save("chandelier", section)
    except (ChandelierError, SetupError) as exc:
        return _refused(str(exc))
    old, mm.chandelier = mm.chandelier, chandeliers.load_layout(mm.infos)
    if _strips(old) != _strips(mm.chandelier):
        return await _restart(mm)
    refresh_scenes(mm, {})          # a zone may have other strips now
    return {"applied": True, "restart": False}


@router.register("app", "chandelier_new")
async def _handle_new(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """{"name", "example"}: make one and open it. The others stay as they are."""
    if mm.infos.get("profile_is_fixed"):
        return _refused(CHOSEN_AT_START)
    known = chandeliers.ids()
    try:
        section = chandeliers.read_section({
            "name": payload.get("name"), "strips": example() if payload.get("example") is True else one_strip()})
        names = {chandeliers.load_layout({"hardware_profile": one}).get("name", "").lower() for one in known}
        if section["name"].lower() in names:
            return _refused("Another chandelier has this name.")
        if payload.get("example") is True:
            zones = [{**zone, "id": f"z{number}", "start": number <= 2}
                     for number, zone in enumerate(suggested_zones(section), 1)]
            section = chandeliers.read_section({**section, "zones": zones})
        profile = chandeliers.free_id()
        SetupStore(profile).save("chandelier", section)
    except (ChandelierError, SetupError) as exc:
        return _refused(str(exc))
    return await _open(mm, profile)


@router.register("app", "chandelier_open")
async def _handle_open(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    profile = payload.get("id")
    if mm.infos.get("profile_is_fixed"):
        return _refused(CHOSEN_AT_START)
    if profile not in chandeliers.ids():
        return _refused("This chandelier is not on this computer any more.")
    if profile == mm.hardware_profile:
        return {"applied": True, "restart": False}
    return await _open(mm, profile)


@router.register("app", "chandelier_remove")
async def _handle_remove(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Its file is set aside, not deleted: it also holds its scenes."""
    profile = payload.get("id")
    if profile in chandeliers.BUILT_IN:
        return _refused("This one comes with the app and stays.")
    if profile == mm.hardware_profile:
        return _refused("This chandelier is open. Open another one first.")
    if profile not in chandeliers.ids():
        return _refused("This chandelier is not on this computer any more.")
    try:
        chandeliers.set_aside(profile)
    except OSError:
        return _refused("The computer could not remove it.")
    return {"applied": True}
