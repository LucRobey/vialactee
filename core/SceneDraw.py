"""
core/SceneDraw.py - Draws a look from a scene: one effect on each strip.

A look is a free mix of strip effects over the zones, one room effect on everything, or one saved look.
The drawer makes a few looks at random, following the chances, then picks one of them. The style and the energy of
the music change the chance of each effect (`When`, transitions/api.py), as much as the scene lets them (`lead`). The
rules and the looks already seen make some looks more likely than others. A lock, a
refusal and a rule "never" or "always" are never broken. "No flash" keeps out the effects that flash, and a
colour list those that paint their own colours: also from a lock and from a saved look.

Pure: it reads a scene, and knows nothing of segments, of the page or of time.
"""
import math
import random
from dataclasses import dataclass
from typing import Any, Collection, Dict, List, Optional, Sequence, Tuple

from core.SceneShape import NUMBERS, OFF
from transitions.api import When, chances

CHANCE = {"rarely": 0.25, "normal": 1.0, "often": 4.0}
RULE = {"rarely": 0.15, "often": 4.0}
TRIES, MORE_TRIES = 24, 120     # looks compared for one draw; more when the rules refuse them all
FEW_LOOKS_PENALTY = 1.4         # with 2 or 3 possible looks, a stronger one would hide the chances
MIX, ROOM, SAVED = "mix", "room", "saved"


@dataclass(frozen=True)
class Effect:
    """What the draw knows of an effect, from config/modes.json."""
    name: str
    room: bool = False
    energy: float = 0.5
    tags: Tuple[str, ...] = ()
    when: When = When()

    @property
    def flashes(self) -> bool:
        return "form:flash" in self.tags

    @property
    def own_colors(self) -> bool:
        """It paints its own rainbow, whatever the colour list."""
        return "color:own-hue" in self.tags


@dataclass(frozen=True)
class Part:
    group: str
    strips: Tuple[str, ...]
    effect: str
    locked: bool = False


@dataclass(frozen=True)
class Look:
    kind: str
    parts: Tuple[Part, ...]
    name: str = ""              # of the saved look
    zone: str = ""              # the only zone that changed

    @property
    def signature(self) -> Tuple[Tuple[str, str], ...]:
        return tuple(sorted((strip, p.effect) for p in self.parts for strip in p.strips))

    @property
    def effects(self) -> Dict[str, str]:
        """{strip: effect}"""
        return {strip: p.effect for p in self.parts for strip in p.strips}


class SceneDraw:
    """
    `zones` and `saved_looks` are already shared out on the strips of this chandelier, without the empty
    ones. `places` gives the middle of each strip. `effects` are those that can play now.
    """

    def __init__(self, scene: Dict[str, Any], zones: Sequence[Tuple[Dict[str, Any], Tuple[str, ...]]],
                 saved_looks: Sequence[Tuple[str, Tuple[Part, ...]]], rules: Sequence[Dict[str, Any]],
                 places: Dict[str, Tuple[float, float]], effects: Dict[str, Effect],
                 members: Dict[str, Collection[str]], rng: Any = random) -> None:
        self._scene, self._places = scene, places
        self._effects, self._members, self._random = effects, members, rng
        self.kept_out = frozenset(name for name, effect in effects.items() if
                                  (scene["no_flash"] and effect.flashes) or (scene["colors"] and effect.own_colors))
        self._zones = zones = [({**zone, "lock": None} if zone["lock"] in self.kept_out else zone, strips)
                               for zone, strips in zones]       # such a lock leaves the zone to the draw

        def playable(name: str, room: bool = False) -> bool:
            effect = effects.get(name)
            return effect is not None and effect.room is room and name not in self.kept_out

        self._strip = {n: CHANCE[c] for n, c in scene["strip_effects"].items() if playable(n)}
        self._room = {n: CHANCE[c] for n, c in scene["room_effects"].items() if playable(n, room=True)}
        self._saved = [(name, parts) for name, parts in saved_looks
                       if any(p.effect != OFF for p in parts) and all(p.effect == OFF or playable(p.effect) for p in parts)]
        self._now: Dict[str, float] = {**self._strip, **self._room}     # the chances with the music of this draw
        self._without = ""
        self._allowed = {zone["group"]: {n: c for n, c in self._strip.items()
                                         if zone["group"] not in scene["refused"].get(n, ())} for zone, _ in zones}
        self._rules = [r for combination in rules for r in combination["rules"]]
        self._must = [c["must"] for c in rules if c["must"]]
        self._twice = max((("yes", "rarely", "never").index(c["twice"]) for c in rules), default=0)
        self.kinds = self._possible_kinds()

    def _possible_kinds(self) -> Dict[str, int]:
        """The kinds of look this scene can make, with their shares."""
        shares, zones = self._scene["shares"], self._zones
        locked = [bool(zone["lock"]) for zone, _ in zones]
        kinds = {}
        lit = any(zone["lock"] != OFF for zone, _ in zones)
        if zones and lit and all(is_locked or self._allowed[zone["group"]] for (zone, _), is_locked in zip(zones, locked)):
            kinds[MIX] = shares["mix"]
        if self._room and not any(locked):          # they cover every zone
            kinds[ROOM] = shares["room"]
        if self._saved and not any(locked):
            kinds[SAVED] = shares["saved"]
        if any(locked) and MIX in kinds:            # nothing else can play
            kinds[MIX] = kinds[MIX] or 1
        return {kind: share for kind, share in kinds.items() if share > 0}

    def accepts(self, look: Look) -> bool:
        """True when this scene, as it is now, could have made this look."""
        if look.kind not in self.kinds:
            return False
        if look.kind == ROOM:
            return look.parts[0].effect in self._room
        if look.kind == SAVED:
            return look.parts in [parts for _, parts in self._saved]
        for zone, strips in self._zones:
            parts = [p for p in look.parts if p.group == zone["group"]]
            if {strip for p in parts for strip in p.strips} != set(strips):
                return False
            if not all(p.effect == zone["lock"] if zone["lock"] else p.effect in self._allowed[zone["group"]] for p in parts):
                return False
        return self._weight(look, None, False) is not None

    # --- one draw ----------------------------------------------------------------

    def draw(self, style: str = "", moment: int = 0, before: Optional[Look] = None, seen: Sequence[Any] = (),
             whole: bool = False, without: str = "") -> Optional[Look]:
        """
        The next look for this music (MusicSnapshot.style and .moment), or None when none can obey the scene.
        `seen`: signatures of the last looks, newest first. `without`: an effect left out of this look, unless it is locked.
        """
        self._listen(style, moment, without)
        whole = whole or bool(without)
        kinds = dict(self.kinds)
        wild = self._random.random() * 100 < self._scene["free"]
        while kinds:
            kind = self._pick(kinds)
            if kind == MIX and not whole and before is not None and before.kind == MIX:
                free = [zone["group"] for zone, _ in self._zones if not zone["lock"]]
                if len(free) > 1 and self._random.random() * 100 < self._scene["one_zone"]:
                    look = self._best(MIX, TRIES, before, seen, wild, only=self._random.choice(free))
                    if look is not None and look.signature != before.signature:
                        return look
            look = (self._best(kind, TRIES, before, seen, wild)
                    or self._best(kind, MORE_TRIES, before, seen, wild))
            if look is not None:
                return look
            del kinds[kind]
        return None

    def _listen(self, style: str, moment: int, without: str) -> None:
        """Strip effects and room effects never take each other's place, so each kind is counted alone."""
        self._without = without
        count = self._scene["lead"] / NUMBERS["lead"][2]
        for pool in (self._strip, self._room):
            suits = chances({name: self._effects[name].when for name in pool}, style, moment)
            self._now.update({name: chance * suits[name] ** count for name, chance in pool.items()})

    def _best(self, kind: str, tries: int, before: Optional[Look], seen: Sequence[Any],
              wild: bool, only: str = "") -> Optional[Look]:
        make = {MIX: self._mix, ROOM: self._one_room, SAVED: self._one_saved}[kind]
        looks = [look for look in (make(before, only) for _ in range(tries)) if look is not None]
        weighed = [(self._weight(look, before, wild), look) for look in looks]
        weighed = [(weight, look) for weight, look in weighed if weight is not None]
        if not weighed:
            return None
        signatures = [look.signature for _, look in weighed]
        possible = len(set(signatures))
        memory = min(self._scene["memory"], max(1, possible // 3))
        penalty = self._scene["repeat"] if possible > 3 else min(self._scene["repeat"], FEW_LOOKS_PENALTY)
        recent = set(seen[:memory])
        scores = [math.exp(weight - (penalty if signature in recent else 0.0))
                  for (weight, _), signature in zip(weighed, signatures)]
        return self._random.choices([look for _, look in weighed], weights=scores)[0]

    def _pick(self, chances: Dict[str, float]) -> str:
        return self._random.choices(list(chances), weights=list(chances.values()))[0]

    # --- the three kinds -----------------------------------------------------------

    def _one_room(self, before: Optional[Look], only: str) -> Optional[Look]:
        choice = {name: self._now[name] for name in self._room if name != self._without}
        if not choice:
            return None
        strips = tuple(strip for _, zone_strips in self._zones for strip in zone_strips)
        return Look(ROOM, (Part("", strips, self._pick(choice)),))

    def _one_saved(self, before: Optional[Look], only: str) -> Look:
        name, parts = self._random.choice(self._saved)
        return Look(SAVED, parts, name=name)

    def _mix(self, before: Optional[Look], only: str) -> Optional[Look]:
        parts: List[Part] = []
        pieces: List[Tuple[str, Tuple[str, ...]]] = []
        for zone, strips in self._zones:
            group = zone["group"]
            if zone["lock"]:
                parts.append(Part(group, strips, zone["lock"], locked=True))
            elif only and group != only:
                kept = [p for p in before.parts if p.group == group] if before is not None else []
                if not kept or any(p.effect not in self._allowed[group] for p in kept):
                    return None
                parts.extend(kept)
            else:
                way = self._random.choices(range(4), weights=zone["cut"])[0]
                pieces.extend((group, piece) for piece in self._cut(strips, way))
        chosen = {p.effect for p in parts if not p.locked}
        locked = {p.effect for p in parts if p.locked and p.effect != OFF}
        most = max(1, self._scene["max_effects"] - len(locked))
        if len(chosen) > most:
            return None
        apart = self._twice == 2 or (self._twice == 1 and self._random.random() < 0.85)
        wanted = min(self._random.randint(1, most), max(1, len(chosen) + len(pieces)))
        if apart:       # as many effects as zones, when the limit allows it
            wanted = max(wanted, min(most, len(self._zones)))
        while len(chosen) < wanted:
            left = {n: self._now[n] for n in self._strip if n not in chosen and n != self._without}
            if not left:
                break
            chosen.add(self._pick(left))
        for group, strips in pieces:
            allowed = self._allowed[group]
            choice = {n: allowed[n] for n in chosen if n in allowed
                      and not (apart and any(p.effect == n and p.group != group for p in parts))}
            if not choice:
                return None
            parts.append(Part(group, strips, self._pick(dict(sorted(choice.items())))))
        return Look(MIX, tuple(parts), zone=only)

    def _cut(self, strips: Tuple[str, ...], way: int) -> List[Tuple[str, ...]]:
        """Together, left and right halves, inside and outside, or each strip alone."""
        line = tuple(sorted(strips, key=lambda strip: self._places.get(strip, (0.0, 0.0))))
        count = len(line)
        if way == 0 or count < 2:
            return [line]
        if way == 1:
            return [line[:(count + 1) // 2], line[(count + 1) // 2:]]
        if way == 3:
            return [(strip,) for strip in line]
        if count < 3:
            return [line]
        side = max(1, count // 4)
        return [line[side:count - side], line[:side] + line[count - side:]]

    # --- what a look is worth --------------------------------------------------------

    def _weight(self, look: Look, before: Optional[Look], wild: bool) -> Optional[float]:
        """The higher, the more likely. None: forbidden."""
        if self._without and any(p.effect == self._without and not p.locked for p in look.parts):
            return None
        weight = 0.0
        for rule in self._rules:
            factor = self._judge(rule, look.parts, before.parts if before is not None else ())
            if factor == 0.0:
                return None
            weight += 0.0 if wild else math.log(factor)
        if not all(any(self._is(subject, p) for p in look.parts) for subject in self._must):
            return None
        return weight

    def _judge(self, rule: Dict[str, Any], parts: Sequence[Part], before: Sequence[Part]) -> float:
        def first(part: Part) -> bool:
            return self._is(rule["a"], part) and self._in(part, rule["a_on"])

        def second(part: Part) -> bool:
            return self._is(rule["b"], part) and self._in(part, rule["b_on"])

        if rule["when"] == "next":
            starts = any(map(first, before))
            met = starts and any(map(second, parts))
        else:
            starts = any(map(first, parts))
            met = any(first(p) and any(second(q) for q in parts if q is not p) for p in parts)
        if rule["verdict"] == "always":
            return 0.0 if starts and not met else 1.0
        if not met:
            return 1.0
        return 0.0 if rule["verdict"] == "never" else RULE[rule["verdict"]]

    def _is(self, subject: str, part: Part) -> bool:
        effect = self._effects.get(part.effect)
        if subject.startswith("x:"):
            return part.effect == subject[2:]
        if effect is None:
            return False
        if subject == "party":
            return effect.when.moment > 0
        if subject == "calm":
            return effect.when.moment < 0
        return subject in effect.tags

    def _in(self, part: Part, group: str) -> bool:
        if not group or part.group in ("", group):      # "" is the whole room
            return True
        return not self._members.get(group, frozenset()).isdisjoint(part.strips)
