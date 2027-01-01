"""
core/WhenCommands.py - When it comes up, for the full app: the map of the page Create, and Adjust on the Scene List.

Reached through connectors/App_Door.py. `kind` is "effects" or "transitions". A place is
{"style": -2..2, "moment": -1..1, "techno": null or -2..2}; what it means is in core/WhenBook.py.
"""
from typing import Any, Dict, Optional

from core.CommandRouter import router
from core.ScenePlay import effects_of
from core.SetupStore import SetupError
from core.WhenBook import EFFECTS, TRANSITIONS, as_page
from transitions.api import chances, transition_shares

Answer = Dict[str, Any]
STYLES = ("rock and roll", "pop", "electro", "techno", "other", "")


def _refused(message: str) -> Answer:
    return {"applied": False, "message": message}


def hears(mm: Any) -> Optional[Answer]:
    """The music as the draws count with it, or None in a silence. `moment` is None until it has been heard enough."""
    if not getattr(mm.listener, "sound_heard", True):
        return None
    return {"style": mm.music_now().style, "moment": mm.moment.now if mm.moment.known else None,
            "counts": mm.decks.live.transitions.get_status().style_state != "off"}


@router.register("app", "when_set")
async def _set(mm: Any, payload: Answer) -> Answer:
    """Move one on the map. Without `place`, it goes back to its first one. The page undoes by sending `before`."""
    kind, name = payload.get("kind"), payload.get("name")
    try:
        before = mm.when.places(kind).get(name) if kind in (EFFECTS, TRANSITIONS) else None
        place = mm.when.move(kind, name, payload.get("place"))
    except SetupError as exc:
        return _refused(str(exc))
    for deck in mm.decks:
        deck.follow_when()
    return {"applied": True, "place": as_page(place), "before": as_page(before), "revision": mm.setup.revision}


@router.register("app", "when_chances")
async def _chances(mm: Any, payload: Answer) -> Answer:
    """What would come up with this music, if every one of them may: {name: share of the draws}, each kind adding up to 1."""
    style, moment = payload.get("style"), payload.get("moment")
    if style not in STYLES or moment not in (-1, 0, 1):
        return _refused("Which music?")
    shares = {}
    for room in (False, True):      # strip effects and room effects never take each other's place
        places = {e.name: e.when for e in effects_of(mm.segments_list, mm.when.effects).values() if e.room == room}
        found = chances(places, style, moment)
        shares.update({name: factor / sum(found.values()) for name, factor in found.items()})
    return {"applied": True, EFFECTS: shares, TRANSITIONS: transition_shares(mm.when.transitions, style, moment)}


@router.register("app", "effect_skip")
async def _skip(mm: Any, payload: Answer) -> Answer:
    """Another look on stage, from the next beat, without this effect. It may come back after that."""
    effect = payload.get("effect")
    if not isinstance(effect, str) or not effect:
        return _refused("Which effect?")
    problem = mm.decks.new_look(mm.decks.live, without=effect)
    return _refused(problem) if problem else {"applied": True}
