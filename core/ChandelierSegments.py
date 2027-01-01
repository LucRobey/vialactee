"""
core/ChandelierSegments.py - Makes one Segment for each strip of the open chandelier.

AXIOM-03: this is the only place of the engine that knows how the wire runs. A strip whose wire comes from
the top, or from the right, has `flip` in its layout (config/chandeliers.py), and its LEDs are numbered
backwards here. Every effect and every transition then sees a standing strip from the floor up, and a lying
one from the left.
"""
from typing import Any, Dict, List, Sequence

import core.Segment as Segment


def make(layout: Dict[str, Any], outputs: Sequence[Any], listener: Any, infos: Dict[str, Any], broken: Any,
         calm: Any) -> List[Segment.Segment]:
    """The segments that write on these outputs, one output after the other, in the order of the wires."""
    segments = []
    for output, leds in enumerate(outputs, 1):
        first = 0
        for strip in layout.get(f"segs_{output}", []):
            indexes = list(range(first, first + strip["size"]))
            first += strip["size"]
            if strip.get("flip"):
                indexes.reverse()
            segment = Segment.Segment(
                strip["name"], listener, leds, indexes, strip["orientation"], infos,
                seg_id=strip.get("id", ""), tags=tuple(strip.get("tags", ())), broken=broken)
            segment.calm = calm.layer(segment.nb_of_leds, segment.coords_array)
            segments.append(segment)
    return segments
