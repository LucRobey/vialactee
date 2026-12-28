"""
core/ChandelierSegments.py - Makes one Segment for each strip of the open chandelier.

AXIOM-03: this is the only place of the engine that knows how the wire runs. A strip whose wire comes from
the top, or from the right, has `flip` in its layout (config/chandeliers.py), and its LEDs are numbered
backwards here. Every effect and every transition then sees a standing strip from the floor up, and a lying
one from the left.
"""
from typing import Any

import core.Segment as Segment


def make(mode_master: Any) -> None:
    """Fill `segments_list`, one output after the other, in the order of the wires."""
    mm = mode_master
    for output, leds in enumerate(mm.leds_list, 1):
        first = 0
        for strip in mm.chandelier.get(f"segs_{output}", []):
            indexes = list(range(first, first + strip["size"]))
            first += strip["size"]
            if strip.get("flip"):
                indexes.reverse()
            segment = Segment.Segment(
                strip["name"], mm.listener, leds, indexes, strip["orientation"], mm.infos,
                seg_id=strip.get("id", ""), tags=tuple(strip.get("tags", ())), broken=mm.broken_effects)
            segment.calm = mm.calm.layer(segment.nb_of_leds, segment.coords_array)
            mm.segments_list.append(segment)
            mm.segments_names_to_index[strip["name"]] = strip["order"]
