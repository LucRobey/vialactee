"""
core/ByHand.py - The light played by hand: the page By hand of the full app.

A person puts an effect on some strips, or chooses the colours, on the deck on stage. From the first touch,
nothing changes by itself there (core/Decks.py) and a Cue List that runs is paused. The other strips keep
their effects. It ends when any scene starts on that deck, or with `back`.

`deck.by_hand` is None, or what is needed to go back: {"scene": id, "cues": True when a Cue List was running,
"color": what the person chose, None when nothing was}. core/ShowKeeper.py saves it.
"""
from typing import Any, Dict

import core.StoragePlaces as StoragePlaces
from core.ScenePlay import ScenePlayer, effects_of
from core.SceneShape import rgb

COLOR_FADE_S = 0.4
MUSIC = ""              # the colours that the music chooses


def take(mm: Any) -> Dict[str, Any]:
    """The deck on stage is in the hands of a person from now on. No effect changes here."""
    deck = mm.decks.live
    mm.decks.forget_wanted()
    if deck.by_hand is None:
        deck.by_hand = {"scene": mm._storage_places.id_of(deck._storage_place), "cues": False, "color": None}
        deck._storage_place = ""
        locked = deck.transitions.get_status().is_locked
        deck.transitions.set_locked(True)       # forgets a change that waits for its beat
        deck.transitions.set_locked(locked)
    if mm.cues.running:
        deck.by_hand["cues"] = True
        mm.cues.pause_by_hand()
    mm._state_dirty = True
    return deck.by_hand


def put_effect(mm: Any, effect: Any, strips: Any) -> str:
    """An effect on these strips, at once. A room effect takes them all. Returns "" or why not."""
    segments = mm.segments_list
    known = effects_of(segments)
    if not isinstance(effect, str) or effect not in known:
        return "This effect does not exist."
    if effect in mm.broken_effects:
        return f"{effect} broke, and is left out until the engine starts again."
    if not known[effect].room:
        if not isinstance(strips, list) or not strips or any(s not in [one.id for one in segments] for s in strips):
            return "These strips are not on the chandelier."
        segments = [segment for segment in segments if segment.id in strips]
        if any(effect not in segment.modes for segment in segments):
            return f"{effect} cannot play on all of these strips."
    take(mm)
    mm.decks.live.use_its_colours()
    for segment in segments:
        segment.force_mode(effect)
    return ""


def put_colors(mm: Any, name: Any) -> str:
    """One list of colours, by its name in the app or its id. MUSIC: the music chooses."""
    mood = mm.mood
    if name != MUSIC:
        own = next((one for one in mm._storage_places.items_of("color_lists") if one["id"] == name), None)
        if own is not None:
            mood.define_palette(name, rgb(own["colors"]))
        elif not isinstance(name, str) or name not in mood.curated_palettes():
            return "This color list was deleted."
    take(mm)["color"] = name
    mood.set_auto_scene(name == MUSIC)
    if name != MUSIC:
        mood.request_palette(name, COLOR_FADE_S)
    return ""


def end(owner: Any) -> None:
    """A scene has started on this deck. For Mode_master, on the one on stage."""
    deck = getattr(getattr(owner, "decks", None), "live", owner)
    held = getattr(deck, "by_hand", None)
    if held is None:
        return
    deck.by_hand = None
    scene = ScenePlayer.of(deck).scene
    if held["color"] is not None and not (scene and scene["colors"]):       # otherwise the scene has set its own
        deck.mood.set_auto_scene(True)


def back(mm: Any) -> str:
    """The Cue List goes on from its cue, or the scene of before comes back, with the fade of the desk."""
    held = mm.decks.live.by_hand
    if held is None:
        return ""
    if held["cues"] and mm.cues.paused and not mm.cues.run():
        return ""
    place, fade = mm._storage_places.find(held["scene"]), mm.decks.saved_fade()
    name = place.name if place is not None else StoragePlaces.FREE.name     # its scene was deleted
    return mm.decks.play(name, fade["fade"], fade["time"])


def put_back(mm: Any, saved: Dict[str, Any]) -> None:
    """After a restart, once the scene of before and the effects are back on the strips."""
    held = take(mm)
    held["cues"] = saved.get("cues") is True
    if isinstance(saved.get("color"), str):
        put_colors(mm, saved["color"])


def state(mm: Any) -> Dict[str, Any]:
    """For the state read twice a second. `color`: the list in use, MUSIC when the music chooses."""
    mood = mm.mood.get_status()
    return {"on": mm.decks.live.by_hand is not None, "color": MUSIC if mood.auto_scene else mood.target_palette}
