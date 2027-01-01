"""
core/DeskCommands.py - What the full app can ask of the decks, the crossfader and the Cue Lists.

Reached through connectors/App_Door.py. An answer may hold `message`, a sentence for the person.
`scene` is the name of a scene, `deck` is "A" or "B".
"""
from typing import Any, Dict

from core.CommandRouter import router
from core.Decks import DESK, FADES, LONGEST_FADE_S
from core.ScenePlay import fixed_effects
from core.SetupStore import SetupError
from core.WhenBook import as_page


def _answer(problem: str = "", **more: Any) -> Dict[str, Any]:
    return {"applied": False, "message": problem} if problem else {"applied": True, **more}


def desk_state(mode_master: Any) -> Dict[str, Any]:
    """For the state read twice a second."""
    decks = mode_master.decks
    return {
        "decks": {deck.name: {"scene": deck._storage_place, "by_hand": deck.by_hand is not None,
                              "playing": _effects(deck)} for deck in decks},
        "live": decks.live.name, "position": round(decks.position, 3), "fading": decks.fade is not None,
        "failed": decks.failed, **decks.saved_fade(), "cues": mode_master.cues.state(),
    }


def _effects(deck: Any) -> Any:
    """What the deck plays. `when`: its place on the map, when the music counted in its choice. `fixed`: the scene names it."""
    strips: Dict[str, int] = {}
    for segment in deck.segments_list:
        effect = segment.target_mode_name if segment.is_in_transition else segment.activ_mode
        strips[effect] = strips.get(effect, 0) + 1
    if deck.by_hand is not None or not deck._storage_place:
        return [{"effect": effect, "strips": count} for effect, count in strips.items()]
    fixed, places = fixed_effects(deck), deck.when.effects
    return [{"effect": effect, "strips": count, "fixed": effect in fixed,
             "when": as_page(places[effect]) if effect in places else None} for effect, count in strips.items()]


@router.register("app", "deck_play")
async def _play(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    return _answer(mm.cues.play_by_hand(payload.get("scene")))


@router.register("app", "deck_load")
async def _load(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Put a scene on one deck. On the one that is not on stage, no lamp changes."""
    if payload.get("deck") not in ("A", "B") or not isinstance(payload.get("scene"), str):
        return _answer("Which deck and which scene?")
    deck, changes = mm.decks[payload["deck"]], mm.decks[payload["deck"]]._storage_place != payload["scene"]
    problem = mm.decks.load(deck, payload["scene"])
    if not problem and changes and deck is mm.decks.live:
        mm.cues.pause_by_hand()
    return _answer(problem)


@router.register("app", "deck_new_look")
async def _new_look(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    if payload.get("deck") not in ("A", "B"):
        return _answer("Which deck?")
    return _answer(mm.decks.new_look(mm.decks[payload["deck"]]))


@router.register("app", "deck_fade")
async def _fade(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Bring a deck on stage with the fade of the desk. Without `deck`, the other one."""
    decks, name = mm.decks, payload.get("deck")
    if name not in ("A", "B", None):
        return _answer("Which deck?")
    deck, before, fade = decks[name] if name else decks.hidden, decks.live, mm.decks.saved_fade()
    decks.fade_to(deck, fade["fade"], fade["time"])
    if deck is not before:
        mm.cues.other_deck_came_in()
    return _answer()


@router.register("app", "deck_position")
async def _position(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """The crossfader moved by hand: 0 is Deck A, 1 is Deck B."""
    position = payload.get("position")
    if type(position) not in (int, float) or not 0 <= position <= 1:
        return _answer("Where is the crossfader?")
    before = mm.decks.live
    mm.decks.move(position)
    if mm.decks.live is not before:
        mm.cues.other_deck_came_in()
    return _answer()


@router.register("app", "desk_set")
async def _set(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Keep the fade of the desk: {"fade": ..., "time": seconds}, both or one."""
    values = {**mm.decks.saved_fade(), **{key: payload[key] for key in ("fade", "time") if key in payload}}
    if values["fade"] not in FADES:
        return _answer("This fade does not exist.")
    if type(values["time"]) not in (int, float) or not 0 <= values["time"] <= LONGEST_FADE_S:
        return _answer(f"The fade time goes from 0 to {LONGEST_FADE_S:g} seconds.")
    try:
        mm.setup.save(DESK, values)
    except SetupError as exc:
        return _answer(str(exc))
    return _answer()


# ---- Cue Lists ----

@router.register("app", "cue_lists")
async def _lists(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    return _answer(lists=mm.cues.lists, changes=mm.cues.changes)


@router.register("app", "cue_list_save")
async def _save(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return _answer(list=mm.cues.save(payload.get("list")))
    except SetupError as exc:
        return _answer(str(exc))


@router.register("app", "cue_list_delete")
async def _delete(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        mm.cues.delete(payload.get("list"))
    except SetupError as exc:
        return _answer(str(exc))
    return _answer()


@router.register("app", "cue_run")
async def _run(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Run, or Resume. {"list", "cue"} are ids; without them, the same list from where it was."""
    return _answer(mm.cues.run(payload.get("list"), payload.get("cue")))


@router.register("app", "cue_pause")
async def _pause(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    mm.cues.pause()
    return _answer()


@router.register("app", "cue_go")
async def _go(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    return _answer(mm.cues.go())


@router.register("app", "cue_back")
async def _back(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    return _answer(mm.cues.back())
