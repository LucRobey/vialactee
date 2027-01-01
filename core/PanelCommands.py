"""
core/PanelCommands.py - Commands sent by the desktop control panel (the pygame window opened by Main.py).

Each handler takes the Mode_master and the command dict, runs synchronously on the
render loop, and returns True when the command was applied.

- set_locked {locked}:           HOLD / LIVE, freezes or resumes automatic transitions.
- set_style_choice {enabled}:    whether the style of the music counts in the draw of the modes; kept in app_config.json.
- set_segment_mode {segment, mode}: puts one segment (or, for a Global Mode, every segment) on a mode.
- set_global_mode {mode}:        puts every segment on a Global Mode and switches to global scope.
- set_mode_scope {scope, mode?}: "global" (unison Global Modes) or "local" (per-segment allocation).
- start_storage_place {name}:    plays a Storage Place (core/StoragePlaces.py) or a scene (core/ScenePlay.py), from the next beat.
- set_mood {palette}:            manual palette pick, pausing auto-scene for DEFAULT_MANUAL_HOLD seconds.
- set_mood_auto {auto_scene}:    turns mood auto-scene on or off.
- tap_beat {at?}:                one press of the Tap key, `at` the time it was pressed (live sound only).
- auto_beat:                     leaves the tapped beat for the guessed one.

select_segment_mode() is also the entry point for the web UI's topology/select_segment_mode
instruction, so a mode picked there switches the transition scope exactly like the panel does.
start_storage_place() is shared with the web UI in the same way (live_deck/start_storage_place).
"""
from typing import Any, Callable, Dict

import core.ByHand as ByHand
import core.ScenePlay as ScenePlay
import core.StoragePlaces as StoragePlaces
import core.TransitionBridge as TransitionBridge
from config.coherence_loader import load_coherence_config
from mood.api import DEFAULT_MANUAL_HOLD
from transitions.api import PolicyError


def _is_global(mode: Any) -> bool:
    return bool(getattr(mode, "IS_GLOBAL", False))


def sync_mode_scope(mode_master: Any, use_global: bool) -> None:
    """
    Switch the transition sector between Global Modes (unison) and Local Modes (per-segment).
    Leaves the Storage Place that was playing: its effects belong to the other scope.
    """
    ScenePlay.ScenePlayer.of(mode_master).leave()
    mode_master.transitions.set_layers((), start=False)
    mode_master._storage_place = "" if use_global else StoragePlaces.FREE.name
    mode_master._use_global_modes = bool(use_global)
    if use_global and mode_master.segments_list:
        sids = [
            str(getattr(s, "id", "") or s.name.replace("Segment ", "", 1))
            for s in mode_master.segments_list
        ]
        policy = {
            "version": 1,
            "settings": {"maxDifferentModes": 1, "temperature": 1.0, "memoryDepth": 8, "repeatPenalty": 3.0},
            "zones": {
                "chandelier": {
                    "segments": sids,
                    "groupings": [{"id": "global-unison", "weight": 1, "groups": [["all"]]}],
                }
            },
            "rules": [],
        }
        mode_master.transitions.configure(policy)
        mode_master._push_installation()
    else:
        mode_master._push_installation()
        try:
            mode_master.transitions.configure(load_coherence_config(mode_master.infos))
        except Exception:
            mode_master.transitions.configure(None)


def _swap_all_to_global(mode_master: Any, norm_name: str) -> None:
    for seg in mode_master.segments_list:
        seg.execute_mode_swap(norm_name)
    sync_mode_scope(mode_master, True)


def _set_locked(mode_master: Any, command: Dict[str, Any]) -> bool:
    mode_master.transitions.set_locked(bool(command.get("locked")))
    return True


def set_style_choice(mode_master: Any, command: Dict[str, Any]) -> bool:
    """Shared with the web UI (live_deck/set_style_choice)."""
    enabled = command.get("enabled")
    if not isinstance(enabled, bool):
        return False
    mode_master.transitions.set_style_choice(enabled)
    mode_master._persist_app_config_value("style_choice", enabled)
    return True


def select_segment_mode(mode_master: Any, segment_ref: Any, mode_name: Any) -> bool:
    """
    Put one segment (or, for a Global Mode, every segment) on a mode and keep the transition
    sector's scope in step with the choice. Shared by the desktop panel and the web UI
    (core/CommandRouter.py), so both leave the sector in the same state.
    """
    if not isinstance(segment_ref, str) or not isinstance(mode_name, str):
        return False
    segment = mode_master._find_segment_by_name(segment_ref)
    if segment is None or segment._normalize_mode_name(mode_name) not in segment.modes:
        return False
    norm_name = segment._normalize_mode_name(mode_name)
    if norm_name in mode_master.broken_effects:
        return False
    is_global = _is_global(segment.modes[norm_name])
    for seg in (mode_master.segments_list if is_global else [segment]):
        seg.execute_mode_swap(norm_name)
    if is_global != bool(getattr(mode_master, "_use_global_modes", False)):
        sync_mode_scope(mode_master, is_global)
    else:
        mode_master._push_installation()
    return True


def _set_segment_mode(mode_master: Any, command: Dict[str, Any]) -> bool:
    return select_segment_mode(mode_master, command.get("segment"), command.get("mode"))


def _set_global_mode(mode_master: Any, command: Dict[str, Any]) -> bool:
    mode_name = command.get("mode")
    if not isinstance(mode_name, str) or not mode_master.segments_list:
        return False
    seg0 = mode_master.segments_list[0]
    norm_name = seg0._normalize_mode_name(mode_name)
    if norm_name not in seg0.modes or norm_name in mode_master.broken_effects or not _is_global(seg0.modes[norm_name]):
        return False
    _swap_all_to_global(mode_master, norm_name)
    return True


def _scope_global(mode_master: Any, command: Dict[str, Any]) -> bool:
    seg0 = mode_master.segments_list[0]
    req = command.get("mode")
    norm_name = seg0._normalize_mode_name(req) if isinstance(req, str) else ""
    if norm_name not in seg0.modes or norm_name in mode_master.broken_effects or not _is_global(seg0.modes[norm_name]):
        gmodes = sorted(k for k in mode_master.broken_effects.healthy(seg0.modes) if _is_global(seg0.modes[k]))
        if not gmodes:
            return False
        norm_name = gmodes[0]
    _swap_all_to_global(mode_master, norm_name)
    return True


def _scope_local(mode_master: Any) -> bool:
    sync_mode_scope(mode_master, False)
    transitions = mode_master.transitions
    music = TransitionBridge.build_music_snapshot(mode_master.listener)
    alloc = transitions.allocate_initial(music) if hasattr(transitions, "allocate_initial") else {}
    for seg in mode_master.segments_list:
        local_modes = sorted(k for k in mode_master.broken_effects.healthy(seg.modes) if not _is_global(seg.modes[k]))
        fallback = local_modes[0] if local_modes else seg.get_current_mode()
        target = alloc.get(seg.name) or alloc.get(getattr(seg, "id", "")) or fallback
        if target in seg.modes:
            seg.execute_mode_swap(target)
    mode_master._push_installation()
    return True


def _set_mode_scope(mode_master: Any, command: Dict[str, Any]) -> bool:
    if not mode_master.segments_list:
        return False
    scope = command.get("scope")
    if scope == "global":
        return _scope_global(mode_master, command)
    if scope == "local":
        return _scope_local(mode_master)
    return False


def start_storage_place(mode_master: Any, name: Any, start: bool = True) -> str:
    """
    Play a Storage Place. Returns "" or, when it cannot play, why; the place playing before then stays.
    With start=False, the effects on stage stay until the next change.
    """
    place = mode_master._storage_places.get(name) if isinstance(name, str) else None
    if place is None:
        return f"No storage place is called {name!r}"
    segments, transitions = mode_master.segments_list, mode_master.transitions
    was_room, was_place = bool(getattr(mode_master, "_use_global_modes", False)), mode_master._storage_place
    zones = load_coherence_config(mode_master.infos)["zones"]
    if isinstance(place, ScenePlay.Scene):
        return _start_scene(mode_master, place, start)
    try:
        layers, room = StoragePlaces.resolve(place, segments, zones)
        if mode_master.broken_effects.reasons:
            layers = mode_master.broken_effects.fit_layers(layers)
            mode_master.broken_effects.changed = True  # forgets what only the previous place needed
        if room != was_room:
            sync_mode_scope(mode_master, room)
        else:
            mode_master._push_installation()  # the draw starts from the effects really on stage
        transitions.set_layers(layers, start=start)
    except (StoragePlaces.PlaceError, PolicyError) as exc:
        if bool(getattr(mode_master, "_use_global_modes", False)) != was_room:
            sync_mode_scope(mode_master, was_room)
            if isinstance(mode_master._storage_places.get(was_place), ScenePlay.Scene):
                ScenePlay.play_scene(mode_master, mode_master._storage_places[was_place], start=False)
            elif was_place:
                transitions.set_layers(StoragePlaces.resolve(mode_master._storage_places[was_place], segments, zones)[0], start=False)
            mode_master._storage_place = was_place
        return str(exc)
    ScenePlay.ScenePlayer.of(mode_master).leave()
    mode_master._storage_place = name
    ByHand.end(mode_master)
    return ""


def _start_scene(mode_master: Any, scene: ScenePlay.Scene, start: bool) -> str:
    """Play a scene made by a person. Its draw is its own, so the room or local scope does not matter to it."""
    was_room = bool(getattr(mode_master, "_use_global_modes", False))
    problem = ScenePlay.play_scene(mode_master, scene, start and not was_room)
    if problem:
        return f"{scene.name} cannot play. {problem}"
    if was_room:        # the scope changes first, and that ends every scene
        sync_mode_scope(mode_master, False)
        ScenePlay.play_scene(mode_master, scene, start)
    mode_master._storage_place = scene.name
    ByHand.end(mode_master)
    return ""


def _start_storage_place(mode_master: Any, command: Dict[str, Any]) -> bool:
    return start_storage_place(mode_master, command.get("name")) == ""


def _set_mood(mode_master: Any, command: Dict[str, Any]) -> bool:
    mood = getattr(mode_master, "mood", None)
    palette = command.get("palette") or command.get("mood")
    if mood is None or not isinstance(palette, str):
        return False
    return bool(mood.request_palette(palette, hold=DEFAULT_MANUAL_HOLD))


def _set_mood_auto(mode_master: Any, command: Dict[str, Any]) -> bool:
    mood = getattr(mode_master, "mood", None)
    auto_scene = command.get("auto_scene")
    if mood is None or not isinstance(auto_scene, bool):
        return False
    mood.set_auto_scene(auto_scene)
    return True


def _tap_beat(mode_master: Any, command: Dict[str, Any]) -> bool:
    at = command.get("at")
    return mode_master.listener.tap_beat(at if isinstance(at, (int, float)) else None) is not None


def _auto_beat(mode_master: Any, command: Dict[str, Any]) -> bool:
    return bool(mode_master.listener.auto_beat())


_HANDLERS: Dict[str, Callable[[Any, Dict[str, Any]], bool]] = {
    "set_locked": _set_locked,
    "set_style_choice": set_style_choice,
    "set_segment_mode": _set_segment_mode,
    "set_global_mode": _set_global_mode,
    "set_mode_scope": _set_mode_scope,
    "start_storage_place": _start_storage_place,
    "set_mood": _set_mood,
    "set_mood_auto": _set_mood_auto,
    "tap_beat": _tap_beat,
    "auto_beat": _auto_beat,
}


# A person who does one of these wants to see it stay: a Cue List that runs is paused.
TAKES_THE_LIGHTS = ("set_segment_mode", "set_global_mode", "set_mode_scope", "start_storage_place")


def apply_panel_command(mode_master: Any, command: Dict[str, Any]) -> bool:
    """Apply a desktop control panel command; marks the state dirty when it was applied."""
    handler = _HANDLERS.get(command.get("type"))
    if handler is None or not handler(mode_master, command):
        return False
    mode_master._state_dirty = True
    return True
