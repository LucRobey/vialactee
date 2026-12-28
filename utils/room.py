"""
utils/room.py - What the room effects know about the whole chandelier: its size, its middle and its cast.

One program plays one chandelier. Mode_master calls `use_room(layout)` before it makes the segments, and
every room effect reads `room_of(segment id)` when it is bound to its strip. Until then, and in the studio
and the tests, the room is the drawing that comes with the app.

The cast gives a role to every strip, from positions only, so that Bar Clock, Construction, Flip-Flop,
Mosaic, Negative Space, Stalagmites and Tableaux play on any chandelier:

- pillars (standing strips), rungs (lying strips below the top) and canopy (lying strips at the top);
- mirror partners: in each group, the first from the left with the first from the right, and so on;
- core and outer pillars, taken in turn from the outside, and low and mid rungs.

A chandelier that has only standing strips, or only lying ones, still gets the three families: see
`_families`. Too few strips in a family are cut into parts, so that four beats can still be counted.
"""
from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Tuple

from config.chandeliers import Line, line_of, original, strips_of, tags_of

# Colour slots into Mode.mood_colors, one for each family (Law 9 complementary segregation by structure).
PILLAR, RUNG, CANOPY = 0, 1, 2
MIDDLE: Tuple[float, float] = (0.5, 0.5)
CANONICAL_PARTS: int = 11       # the number of parts that the pace of the cast effects was made for


@dataclass
class Part:
    """One light fixture of a cast: a strip, or a share of a strip."""
    key: str                    # the id of the strip, with /1, /2... when the strip is cut
    strip: str
    family: int
    x: float
    y: float
    left: bool
    third: int = -1             # -1: from the whole strip. 0, 1, 2: from this third, counted from its first LED
    cut: Tuple[int, int] = (0, 1)   # (number, out of how many) inside that
    low: bool = True            # rungs only
    group: str = ""
    order: int = 0              # when Construction switches it on
    pair: int = -1              # its mirror pair, or -1
    side: int = 0

    def slice(self, lamps: int) -> Tuple[int, int]:
        """First and last+1 LED, on a strip of this many LEDs."""
        start, stop = (0, lamps) if self.third < 0 else (self.third * lamps // 3, (self.third + 1) * lamps // 3)
        number, out_of = self.cut
        return start + (stop - start) * number // out_of, start + (stop - start) * (number + 1) // out_of


class Cast:
    """The roles of all the parts. Every segment reads the same one, so they agree without talking."""

    def __init__(self, lines: Dict[str, Line], tags: Dict[str, Sequence[str]]) -> None:
        parts = _cut_small_families(_families(lines, tags))
        pillars = sorted((p for p in parts if p.family == PILLAR), key=_pillar_place)
        canopy = sorted((p for p in parts if p.family == CANOPY), key=lambda p: (p.x, p.cut))
        rungs = [p for p in parts if p.family == RUNG]
        _give_both_floors(rungs)
        rungs.sort(key=lambda p: (not p.left, not p.low, p.x, p.cut))
        low, mid = ([p for p in sorted(rungs, key=lambda p: (p.x, p.cut)) if p.low is wanted] for wanted in (True, False))
        everything = pillars + rungs + canopy

        pairs = [pair for group in (pillars, low, mid, canopy) for pair in _pairs(group)]
        for number, pair in enumerate(pairs):
            for side, part in enumerate(pair):
                part.pair, part.side = number, side
        for i, p in enumerate(pillars):
            p.group = "core_pillar" if min(i, len(pillars) - 1 - i) % 2 else "outer_pillar"
        for p in rungs:
            p.group = "low_rung" if p.low else "mid_rung"
        for p in canopy:
            p.group = "wing" if p.pair >= 0 else "crown"

        def of(*groups: str) -> List[Part]:
            return [p for group in groups for p in everything if p.group == group]

        self.build: Tuple[Part, ...] = tuple(sorted(everything, key=lambda p: (
            ("core_pillar", "low_rung", "outer_pillar", "mid_rung", "wing", "crown").index(p.group),
            -p.pair if p.group == "core_pillar" else p.pair, p.side)))
        for number, part in enumerate(self.build):
            part.order = number

        self.parts: Dict[str, Part] = {p.key: p for p in everything}
        self.pillars, self.rungs, self.canopy, self.rung_order = (
            tuple(p.key for p in group) for group in (pillars, rungs, canopy, low + mid))
        self.all: Tuple[str, ...] = self.pillars + self.rungs + self.canopy
        self.pairs: Tuple[Tuple[str, str], ...] = tuple((a.key, b.key) for a, b in pairs)
        # The families that exist, in the order kick, snare, hi-hat.
        self.families: Tuple[int, ...] = tuple(f for f in (PILLAR, RUNG, CANOPY) if any(p.family == f for p in everything))
        self.poses = _poses(pillars, rungs, canopy, of)
        self.by_strip: Dict[str, Tuple[Part, ...]] = {
            strip: tuple(sorted((p for p in everything if p.strip == strip), key=lambda p: (p.third, p.cut)))
            for strip in lines}

    def slot(self, key: str) -> int:
        part = self.parts.get(key)
        return part.family if part is not None else PILLAR


# ---- who plays what ----------------------------------------------------------------------

def _families(lines: Dict[str, Line], tags: Dict[str, Sequence[str]]) -> List[Part]:
    middle = {k: ((a + c) / 2, (b + d) / 2) for k, (a, b, c, d) in lines.items()}

    def whole(strip: str, family: int) -> Part:
        return Part(strip, strip, family, *middle[strip], left="half:left" in tags[strip],
                    low="tier:mid" not in tags[strip])

    lying = [k for k in lines if any(t.startswith("tier:") for t in tags[k])]
    standing = [k for k in lines if k not in lying]
    if standing and lying:
        return [whole(k, PILLAR if k in standing else CANOPY if "tier:canopy" in tags[k] else RUNG) for k in lines]
    if len(lines) == 3:         # the longest leads
        def length(k: str) -> float:
            a, b, c, d = lines[k]
            return abs(c - a) + abs(d - b)
        longest = sorted(lines, key=length, reverse=True)
        return [whole(k, longest.index(k)) for k in lines]
    if lying and len({round(middle[k][1]) for k in lying}) >= 3:       # shelves: from the floor to the top
        shelves = sorted(lying, key=lambda k: (-middle[k][1], middle[k][0]))
        return [whole(k, shelves.index(k) * 3 // len(shelves)) for k in lines]
    parts = []                  # a curtain, or one strip alone: each strip carries the three families
    for k, (a, b, c, d) in lines.items():
        for third in range(3):
            share = (third + 0.5) / 3
            parts.append(Part(f"{k}/{third + 1}", k, third, a + (c - a) * share, b + (d - b) * share,
                              left="half:left" in tags[k], third=third))
    return parts


def _cut_small_families(parts: List[Part]) -> List[Part]:
    """1 or 2 pillars or rungs become 4 parts, and 1 canopy strip becomes 3."""
    cut = []
    for family in (PILLAR, RUNG, CANOPY):
        members = [p for p in parts if p.family == family]
        pieces = {1: 3 if family == CANOPY else 4, 2: 1 if family == CANOPY else 2}.get(len(members), 1)
        members.sort(key=lambda p: p.x)
        for place, p in enumerate(members):
            for number in range(pieces):
                piece = Part(p.key if pieces == 1 else f"{p.key}/{'abcd'[number]}", p.strip, family, p.x, p.y,
                             p.left, p.third, (number, pieces), p.low)
                if pieces > 1 and family == RUNG:       # both floors and both sides exist
                    piece.low = number % 2 == 0
                    piece.left = number < 2 if pieces == 4 else place == 0
                if pieces == 2 and family == PILLAR:
                    piece.left = place == 0
                cut.append(piece)
    return cut


def _pillar_place(part: Part) -> Tuple[float, int]:
    """From the left. Two pillars cut in two are mirrored: their feet are the core, their heads are outside."""
    number, out_of = part.cut
    return part.x, -number if out_of == 2 and part.left else number


def _give_both_floors(rungs: List[Part]) -> None:
    if len({p.low for p in rungs}) == 1 and len(rungs) > 1:
        for i, p in enumerate(sorted(rungs, key=lambda p: (p.x, -p.y))):
            p.low = i % 2 == 0


def _pairs(group: List[Part]) -> List[Tuple[Part, Part]]:
    return [(group[i], group[-1 - i]) for i in range(len(group) // 2)]


def _poses(pillars: List[Part], rungs: List[Part], canopy: List[Part], of: Any) -> Tuple[Tuple[FrozenSet[str], ...], ...]:
    """Held poses for Tableaux, grouped by density (sparse / medium / full). A pose that nobody plays is left out."""
    core, outer, low, mid = of("core_pillar"), of("outer_pillar"), of("low_rung"), of("mid_rung")
    crown = of("crown") or canopy
    half = len(pillars) / 2
    left = [p for i, p in enumerate(pillars) if i < half] + [p for p in rungs if p.left]
    right = [p for i, p in enumerate(pillars) if i >= half] + [p for p in rungs if not p.left]
    everything = pillars + rungs + canopy
    wanted = (
        (core + crown,                  # the gate
         core,
         canopy,
         outer,
         low,                           # low floor
         mid + crown),                  # upper floors
        (pillars,
         left,                          # left ladder
         right,                         # right ladder
         rungs,
         outer + canopy,                # outer frame
         core + crown + low),           # gate + low floor
        (everything,
         pillars + rungs,               # both ladders
         pillars + canopy,
         [p for p in everything if p not in core]),
    )
    return tuple(tuple(dict.fromkeys(frozenset(p.key for p in pose) for pose in density if pose)) for density in wanted)


# ---- the room ----------------------------------------------------------------------------

@dataclass(frozen=True)
class Place:
    """One strip for the effects that draw over the whole room (utils/global_mode.py)."""
    x: float                    # its first LED, and the way to the next one
    y: float
    dx: float
    dy: float
    role: str                   # pillar, bridge or canopy
    tier: str                   # pillar, canopy, mid or low
    half: str
    inner: bool
    column: int                 # 0 to 3 from the left


class Room:
    def __init__(self, layout: Dict[str, Any]) -> None:
        strips = {strip["id"].lower(): strip for _, strip in strips_of(layout)}
        lines = {}
        for k, strip in strips.items():
            a, b, c, d = line_of(strip)
            if strip.get("flip"):       # as the effects see it: from its last LED to its first one
                dx, dy = strip["step"]["x"], strip["step"]["y"]
                a, b, c, d = c - dx, d - dy, a - dx, b - dy
            lines[k] = a, b, c, d
        size = layout.get("room")
        self.max_x: float = float(size["x"] if size else max(1.0, *(max(a, c) for a, b, c, d in lines.values())))
        self.max_y: float = float(size["y"] if size else max(1.0, *(max(b, d) for a, b, c, d in lines.values())))
        # Where the waves start, as a share of the width and of the height.
        self.middle: Tuple[float, float] = tuple(layout.get("middle", MIDDLE))
        # All at one height, or one above the other: the picture then runs along the only direction there is.
        self.is_row: bool = self.max_y < 0.05 * self.max_x
        self.is_column: bool = self.max_x < 0.05 * self.max_y
        self.cast = Cast(lines, {k: strip.get("tags") or tags_of(lines)[k] for k, strip in strips.items()})
        across = sorted(lines, key=lambda k: lines[k][0] + lines[k][2])
        self.places: Dict[str, Place] = {
            k: self._place(strip, lines[k], min(across.index(k), len(across) - 1 - across.index(k)))
            for k, strip in strips.items()}

    def _place(self, strip: Dict[str, Any], line: Line, from_outside: int) -> Place:
        a, b, c, d = line
        parts, tags = self.cast.by_strip[strip["id"].lower()], strip.get("tags", ())
        if len({p.family for p in parts}) > 1:      # it carries every family: basses outside, then mids, then highs
            role, tier, inner = (("pillar", "pillar", False), ("pillar", "pillar", True),
                                 ("canopy", "canopy", False))[from_outside % 3]
        elif parts[0].family == PILLAR:
            role = tier = "pillar"
            inner = "pos:inner" in tags or not any(t.startswith("pos:") for t in tags) and parts[0].group == "core_pillar"
        elif parts[0].family == CANOPY:
            role, tier, inner = "canopy", "canopy", False
        else:
            role, tier, inner = "bridge", "low" if len(parts) == 1 and parts[0].low else "mid", False
        column = strip.get("column", min(3, int(2 * (a + c) / self.max_x)))
        size = max(1, strip["size"])
        return Place(a, b, (c - a) / size, (d - b) / size, role, tier,
                     "right" if "half:right" in tags else "left", inner, column)


_room: Optional[Room] = None
_drawings: Dict[str, Room] = {}
_alone: Optional[Cast] = None


def use_room(layout: Optional[Dict[str, Any]]) -> None:
    """The chandelier of this program. None goes back to the one that comes with the app."""
    global _room
    _room = None if layout is None else Room(layout)


def _drawing(name: str) -> Room:
    if name not in _drawings:
        _drawings[name] = Room(original(name))
    return _drawings[name]


def room_of(strip: str) -> Room:
    """The room this strip hangs in. The studio and the tests also ask for strips of the small chandelier."""
    if _room is not None:
        return _room
    small = _drawing("small")
    return small if strip in small.cast.by_strip else _drawing("full")


def cast_of(strip: str) -> Cast:
    """The cast this strip plays in. A strip that is in no drawing plays a whole chandelier alone."""
    global _alone
    cast = room_of(strip).cast
    if strip in cast.by_strip:
        return cast
    if _alone is None:
        _alone = Cast({"": (0.0, 0.0, 300.0, 0.0)}, {"": ("tier:canopy", "half:left")})
    return _alone
