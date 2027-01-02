"""
core/SceneCommands.py - What the Scene List and the page Create of the full app can ask (page "app").

- scene_book:              everything these pages show: scenes, combinations, colour lists, effects, groups.
- scene_save, scene_delete, combination_save, combination_delete, color_list_save, color_list_delete.
- scene_play {id}:         start a scene or a place of the app.
- scene_try {scene}:       draw many looks from a scene that may not be saved yet. The stage is not touched.
- look_now:                the look on stage, as the parts of a saved look.
- effect_setting {effect, key, value} and effect_factory {effect}: the Effects page.

A saved change reaches at once every deck that plays the scene.
"""
import asyncio
from typing import Any, Dict, List

import core.StoragePlaces as StoragePlaces
from config.coherence_loader import load_coherence_config
from core.CommandRouter import router
from core.EffectGuard import SAFE_LIGHT
from core.SceneBook import APP, SECTIONS, Scene, SceneBook
from core.SceneGroups import REST, center, groups, zones_of
from core.ScenePlay import ScenePlayer, drawer, effects_of, why_dark
from core.SceneShape import CHANCES, CUT, NUMBERS, SHARES, TRANSITIONS, check_scene
from core.SetupStore import SetupError
from core.WhenBook import as_page
from transitions.api import SHARP_TRANSITIONS

Answer = Dict[str, Any]
TRIED = 200             # looks drawn by scene_try
SHOWN = 6
STYLES = ("rock and roll", "", "electro")


def _refused(message: str) -> Answer:
    return {"applied": False, "message": message}


def _book(mm: Any) -> SceneBook:
    return mm._storage_places


def decks_of(mm: Any) -> List[Any]:
    """Every set of segments that can play a scene."""
    return list(mm.decks)


def scene_state(mm: Any) -> Answer:
    """What the pages read twice a second. The page of the engine's state is made in connectors/App_Door.py."""
    book = _book(mm)
    return {"scene": book.id_of(mm._storage_place),
            "scenes": [{"id": book.id_of(name), "name": name} for name in book]}


# --- read ------------------------------------------------------------------------

def _as_scene(place: Any, blank: Answer, found: List[Answer], segments: List[Any], named: Answer) -> Any:
    """A place of the app as a new scene, to start from. None when a scene cannot say the same."""
    zones, taken, chosen = [], set(), [layer for layer in place.layers if layer.effect == StoragePlaces.AUTO]
    if len(chosen) > 1:
        return None
    for layer in place.layers:
        strips = set(StoragePlaces.strips_of(layer.group, segments, named))
        group = next((g["id"] for g in found if set(g["strips"]) == strips), None)
        if strips and strips | taken == {s.id for s in segments}:
            group = REST
        taken |= strips
        if group is None:
            return None
        zones.append({"group": group, "lock": None if layer in chosen else layer.effect})
    allowed = chosen[0].allowed if chosen else ()
    lists = {key: {e: "normal" for e in blank[key] if not allowed or e in allowed} for key in ("strip_effects", "room_effects")}
    return check_scene({"name": f"{place.name} copy", "zones": zones if len(zones) > 1 else blank["zones"], **lists})


@router.register("app", "scene_book")
async def _scene_book(mm: Any, payload: Answer) -> Answer:
    book, segments, zones = _book(mm), mm.segments_list, zones_of(mm)
    come_up = mm.when.transitions        # those that come up by themselves
    settings, named = mm._get_effective_mode_settings(), load_coherence_config(mm.infos)["zones"]
    found = groups(segments, zones)
    effects = [{"name": e.name, "room": e.room, "energy": e.energy, "tags": e.tags, "flashes": e.flashes,
                "broken": e.name in mm.broken_effects, "when": as_page(e.when),
                "settings": mm.mode_settings_catalog.get(e.name, {}).get("settings", []),
                "values": settings.get(e.name, {})} for e in effects_of(segments, mm.when.effects).values()]
    blank = check_scene({"name": "New scene", "zones": [{"group": g["id"]} for g in found if g["first"]],
                         "strip_effects": {e["name"]: "normal" for e in effects if not e["room"]},
                         "room_effects": {e["name"]: "normal" for e in effects if e["room"]}})
    return {"applied": True, "revision": mm.setup.revision,
            **{section: book.items_of(section) for section in SECTIONS},
            "app_places": [{"id": APP + p.name, "name": p.name, "copy": _as_scene(p, blank, found, segments, named)}
                           for p in book.values() if not isinstance(p, Scene)],
            "app_colors": [{"id": name, "name": name, "colors": ["#%02x%02x%02x" % c for c in colors]}
                           for name, colors in mm.mood.curated_palettes().items()],
            "effects": effects, "groups": found, "blank": blank,
            "strips": [{"id": s.id, "lamps": s.nb_of_leds, "center": center(s)} for s in segments],
            "chances": CHANCES, "numbers": NUMBERS, "usual": {"cut": CUT, "shares": SHARES, "rest": REST},
            "transitions": [{"name": t, "sharp": t in SHARP_TRANSITIONS, "when": as_page(come_up[t]) if t in come_up else None}
                            for t in TRANSITIONS]}


@router.register("app", "look_now")
async def _look_now(mm: Any, payload: Answer) -> Answer:
    player = ScenePlayer.of(mm)
    if player.look is not None and player.shows_its_look():
        parts = [{"group": p.group, "strips": p.strips, "effect": p.effect} for p in player.look.parts]
        return {"applied": True, "kind": player.look.kind, "parts": parts}
    parts = [{"group": s.id, "strips": [s.id], "effect": s.target_mode_name if s.is_in_transition else s.activ_mode}
             for s in mm.segments_list]
    if any(p["effect"] == SAFE_LIGHT for p in parts):
        return _refused("An effect broke, and the safe light is on stage. Try again after the next change.")
    room = effects_of(mm.segments_list)
    kind = "room" if any(p["effect"] in room and room[p["effect"]].room for p in parts) else "mix"
    return {"applied": True, "kind": kind, "parts": parts}


@router.register("app", "scene_try")
async def _scene_try(mm: Any, payload: Answer) -> Answer:
    try:
        scene = check_scene(payload.get("scene"), _kinds(mm))
    except SetupError as exc:
        return _refused(str(exc))
    draw = drawer(mm, scene, _book(mm))
    problem = why_dark(draw, scene)
    if problem:
        return {"applied": True, "problem": problem, "looks": [], "effects": {}, "kinds": {}, "drawn": 0, "different": 0}
    before, seen, looks = None, [], {}
    effects: Dict[str, int] = {}
    kinds: Dict[str, int] = {}
    drawn = 0
    for turn in range(TRIED):
        look = draw.draw(STYLES[turn // 9 % 3], turn // 3 % 3 - 1, before, seen)       # from calm to strong, rock to electronic
        if look is not None:
            before, drawn = look, drawn + 1
            seen = [look.signature, *seen][:20]
            looks.setdefault(look.signature, look)
            kinds[look.kind] = kinds.get(look.kind, 0) + 1
            for effect in {p.effect for p in look.parts}:
                effects[effect] = effects.get(effect, 0) + 1
        await asyncio.sleep(0)      # the show goes first
    return {"applied": True, "problem": "", "drawn": drawn, "different": len(looks), "effects": effects, "kinds": kinds,
            "looks": [{"kind": x.kind, "name": x.name,
                       "parts": [{"group": p.group, "strips": p.strips, "effect": p.effect} for p in x.parts]}
                      for x in list(looks.values())[:SHOWN]]}


# --- write -----------------------------------------------------------------------

def _kinds(mm: Any) -> Dict[str, bool]:
    return {name: effect.room for name, effect in effects_of(mm.segments_list).items()}


def refresh_scenes(mm: Any, renamed: Dict[str, str]) -> str:
    """Every deck follows. Returns why the scene on stage cannot, "" otherwise."""
    problem = ""
    for deck in decks_of(mm):
        deck._storage_place = renamed.get(deck._storage_place, deck._storage_place)
        problem = ScenePlayer.of(deck).refresh() or problem
    return problem


async def _save(mm: Any, section: str, raw: Any) -> Answer:
    book = _book(mm)
    before = book.item(section, raw.get("id")) if isinstance(raw, dict) else None
    if section == "scenes" and isinstance(raw, dict):       # what was deleted since is forgotten
        for field, where in (("combinations", "combinations"), ("colors", "color_lists")):
            if isinstance(raw.get(field), list):
                raw = {**raw, field: [i for i in raw[field] if book.item(where, i) is not None
                                      or (where == "color_lists" and i in mm.mood.curated_palettes())]}
    try:
        item = book.save(section, raw, _kinds(mm))
    except SetupError as exc:
        return _refused(str(exc))
    renamed = {before["name"]: item["name"]} if section == "scenes" and before is not None else {}
    problem = refresh_scenes(mm, renamed)
    return {"applied": True, "item": item, "revision": mm.setup.revision,
            "warning": f"Saved. The stage keeps the scene as it was before: {problem}" if problem else ""}


async def _delete(mm: Any, section: str, item_id: Any) -> Answer:
    item = _book(mm).item(section, item_id)
    decks = [d for d in decks_of(mm) if section == "scenes" and item is not None and d._storage_place == item["name"]]
    if any(d is mm.decks.live for d in decks) or (decks and not mm.decks.at_rest):
        return _refused(f"{item['name']} is on stage. Start another scene first.")
    try:
        _book(mm).delete(section, item_id)
    except SetupError as exc:
        return _refused(str(exc))
    for deck in decks:          # nobody sees it there
        deck.load(StoragePlaces.FREE.name)
    refresh_scenes(mm, {})
    return {"applied": True, "revision": mm.setup.revision}


def _register(section: str, action: str) -> None:
    @router.register("app", f"{action}_save")
    async def _on_save(mm: Any, payload: Answer) -> Answer:
        return await _save(mm, section, payload.get("item"))

    @router.register("app", f"{action}_delete")
    async def _on_delete(mm: Any, payload: Answer) -> Answer:
        return await _delete(mm, section, payload.get("id"))


for _section, _action in (("scenes", "scene"), ("combinations", "combination"), ("color_lists", "color_list")):
    _register(_section, _action)


@router.register("app", "scene_play")
async def _scene_play(mm: Any, payload: Answer) -> Answer:
    place = _book(mm).find(payload.get("id"))
    if place is None:
        return _refused("This scene was deleted.")
    problem = mm.cues.play_by_hand(place.name)      # with the fade of the desk
    return _refused(problem) if problem else {"applied": True}


# --- the Effects page --------------------------------------------------------------

def _follow_settings(mm: Any) -> None:
    for deck in decks_of(mm):       # a scene that has its own values keeps them
        ScenePlayer.of(deck).apply_settings()


@router.register("app", "effect_setting")
async def _effect_setting(mm: Any, payload: Answer) -> Answer:
    result = await router.dispatch(mm, {"page": "mode_settings", "action": "set_mode_setting", "payload": {
        "mode": payload.get("effect"), "key": payload.get("key"), "value": payload.get("value")}})
    if not result.get("applied"):
        return _refused("This value cannot be used.")
    _follow_settings(mm)
    return {"applied": True, "value": result["value"]}


@router.register("app", "effect_factory")
async def _effect_factory(mm: Any, payload: Answer) -> Answer:
    effect = payload.get("effect")
    if effect not in mm.mode_settings_catalog:
        return _refused("This effect has no settings.")
    values = mm._mode_settings_defaults_for_mode(effect)
    mm.mode_settings = {**mm._copy_mode_settings_map(mm.mode_settings), effect: values}
    mm._apply_active_mode_settings()
    mm._persist_mode_settings()
    _follow_settings(mm)
    return {"applied": True, "values": values}
