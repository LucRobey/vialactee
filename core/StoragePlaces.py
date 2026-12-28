"""
core/StoragePlaces.py - Storage Places: what may play where, saved under a name.

A place is a list of layers. Each layer covers one group of segments ("all", a zone of the
coherence file, a tag such as "tier:low", or a segment id) with one effect. The effect is either
named, and never changes, or AUTO, and the algorithm draws among the effects the layer allows.

Reads config/storage_places.json and translates places into the LayerSpec door of transitions.api.
Starting a place is done by core/PanelCommands.start_storage_place.
"""
from dataclasses import dataclass
import json
import logging
import os
from typing import Any, Dict, Sequence, Tuple

from transitions.api import LayerSpec

logger = logging.getLogger("StoragePlaces")

AUTO = "AUTO"
PLACES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "storage_places.json")


class PlaceError(ValueError):
    """A place that cannot be read or cannot play, with a reason a person can act on."""


@dataclass(frozen=True)
class Layer:
    group: str
    effect: str = AUTO
    allowed: Tuple[str, ...] = ()  # AUTO only; empty = every effect


@dataclass(frozen=True)
class StoragePlace:
    name: str
    layers: Tuple[Layer, ...]


FREE = StoragePlace("Free", (Layer("all"),))  # no limits: always there, and playing at startup


def _parse_layer(place: str, raw: Any) -> Layer:
    if not isinstance(raw, dict) or set(raw) - {"group", "effect", "allowed"}:
        raise PlaceError(f"'{place}': a layer has only 'group', 'effect' and 'allowed'")
    group, effect, allowed = raw.get("group"), raw.get("effect", AUTO), raw.get("allowed", [])
    if not isinstance(group, str) or not group or not isinstance(effect, str) or not effect:
        raise PlaceError(f"'{place}': a layer needs a group and an effect")
    if not isinstance(allowed, list) or not all(isinstance(m, str) for m in allowed):
        raise PlaceError(f"'{place}': 'allowed' must be a list of effect names")
    if effect != AUTO and allowed:
        raise PlaceError(f"'{place}': only an AUTO layer has a list of allowed effects")
    return Layer(group, effect, tuple(allowed))


def parse_places(raw: Any) -> Dict[str, StoragePlace]:
    """Turn the content of storage_places.json into {name: place}, "Free" first. Raises PlaceError."""
    if not isinstance(raw, dict) or not isinstance(raw.get("places"), list):
        raise PlaceError("The file must hold a list named 'places'")
    places = {FREE.name: FREE}
    for entry in raw["places"]:
        name = entry.get("name") if isinstance(entry, dict) else None
        if not isinstance(name, str) or not name.strip() or name in places:
            raise PlaceError(f"Missing or repeated place name: {name!r}")
        layers = entry.get("layers")
        if not isinstance(layers, list) or not layers:
            raise PlaceError(f"'{name}' has no layers")
        places[name] = StoragePlace(name, tuple(_parse_layer(name, layer) for layer in layers))
    return places


def load_places(path: str = PLACES_PATH) -> Dict[str, StoragePlace]:
    """Read the places. A missing or broken file never stops the show: it leaves "Free" alone."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return parse_places(json.load(f))
    except (OSError, ValueError) as exc:  # PlaceError and JSONDecodeError are ValueErrors
        logger.warning("(SP) Storage places not loaded, only '%s' is available: %s", FREE.name, exc)
        return {FREE.name: FREE}


def strips_of(group: str, segments: Sequence[Any], zones: Dict[str, Any]) -> Tuple[str, ...]:
    """The strips of a group: "all", a zone of the segments file, a tag or one strip."""
    ids = tuple(s.id for s in segments)
    if group == "all":
        return ids
    if group in zones:
        return tuple(sid for sid in ids if sid in zones[group]["segments"])
    return tuple(s.id for s in segments if group == s.id or group in s.tags)


def resolve(place: StoragePlace, segments: Sequence[Any], zones: Dict[str, Any]) -> Tuple[Tuple[LayerSpec, ...], bool]:
    """
    Return (layers for the transition sector, whether the place plays room effects). Raises PlaceError.

    A room effect draws one picture over every segment, so it needs a single layer on "all", and a
    list cannot mix room effects with the others. The sector itself checks the rest.
    """
    if place.layers == FREE.layers:
        return (), False
    modes = {name: bool(getattr(mode, "IS_GLOBAL", False)) for s in segments for name, mode in s.modes.items()}
    specs, kinds, room_names = [], set(), []
    for layer in place.layers:
        members = strips_of(layer.group, segments, zones)
        if not members:         # this chandelier has no such strip
            continue
        names = layer.allowed if layer.effect == AUTO else (layer.effect,)
        for name in names:
            if name not in modes:
                raise PlaceError(f"No effect is called '{name}'")
            if modes[name]:
                room_names.append(name)
        kinds.update(modes[name] for name in names)
        if not names:
            kinds.add(False)  # "every effect" means every effect the draw uses today
        specs.append(LayerSpec(members, "" if layer.effect == AUTO else layer.effect, layer.allowed))
    if not specs:
        raise PlaceError(f"No segment in the group '{place.layers[0].group}'")
    if room_names and (len(kinds) > 1 or len(specs) > 1):
        raise PlaceError(f"'{room_names[0]}' fills the whole room: it needs one layer on 'all', with only room effects")
    return tuple(specs), bool(room_names)
