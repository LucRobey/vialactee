"""
core/SceneGroups.py - The groups of strips that a scene may speak of, on any chandelier.

A group is a tag of the strips, such as "tier:canopy", a zone drawn by a person on the Chandelier
page, or one strip. Nothing here knows the names of the strips of one chandelier.
"""
from typing import Any, Dict, List, Sequence, Tuple

REST = "rest"
TAGS = (("orientation:vertical", "Standing"), ("tier:canopy", "Top"), ("tier:mid", "Middle"), ("tier:low", "Low"),
        ("orientation:horizontal", "Lying"), ("half:left", "Left"), ("half:right", "Right"),
        ("pos:outer", "Outer"), ("pos:inner", "Inner"))
FIRST_TAGS = ("orientation:vertical", "tier:canopy")     # what a new scene speaks of, without zones drawn


def groups(segments: Sequence[Any], zones: Sequence[Dict[str, Any]] = ()) -> List[Dict[str, Any]]:
    """[{id, name, strips, first}] in the order of the page. `first`: a new scene starts with it."""
    everything = {s.id for s in segments}
    drawn = [{"id": z["id"], "name": z["name"], "strips": [i for i in z["strips"] if i in everything],
              "first": bool(z.get("start"))} for z in zones]
    seen = [set(g["strips"]) for g in drawn]
    found = [g for g in drawn if g["strips"]]
    for tag, name in TAGS:
        strips = [s.id for s in segments if tag in s.tags]
        if strips and set(strips) != everything and set(strips) not in seen:
            seen.append(set(strips))
            found.append({"id": tag, "name": name, "strips": strips,
                          "first": tag in FIRST_TAGS and not any(g["first"] for g in drawn)})
    return found


def members(group: str, segments: Sequence[Any], zones: Sequence[Dict[str, Any]] = ()) -> Tuple[str, ...]:
    """The strips of a group; none when it is gone."""
    for zone in zones:
        if zone["id"] == group:
            return tuple(s.id for s in segments if s.id in zone["strips"])
    return tuple(s.id for s in segments if group == s.id or group in s.tags)


def share_out(names: Sequence[str], segments: Sequence[Any],
              zones: Sequence[Dict[str, Any]] = ()) -> List[Tuple[str, Tuple[str, ...]]]:
    """Each group takes its strips among those still free, REST takes what is left. No strip is in two groups."""
    free = [s.id for s in segments]
    shared = []
    for name in names:
        wanted = free if name == REST else members(name, segments, zones)
        strips = tuple(i for i in wanted if i in free)
        free = [i for i in free if i not in strips]
        shared.append((name, strips))
    return shared


def zones_of(owner: Any) -> Sequence[Dict[str, Any]]:
    """The zones drawn on the Chandelier page, when it has any."""
    ask = getattr(owner, "chandelier_zones", None)
    return ask() if ask is not None else ()


def center(segment: Any) -> Tuple[float, float]:
    """The middle of a strip, to tell left from right."""
    coords = getattr(segment, "coords_array", None)
    return (0.0, 0.0) if coords is None else (float(coords[:, 0].mean()), float(coords[:, 1].mean()))
