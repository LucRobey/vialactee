"""
core/ScenePlay.py - Plays a scene made by a person on one set of segments.

The owner is whatever holds the segments: one deck (core/Decks.py). It needs segments_list,
transitions, broken_effects, mood, _storage_places (a core/SceneBook.py) and _get_effective_mode_settings().
Everything that a playing scene remembers is in the ScenePlayer of its owner, so two decks never mix.

core/PanelCommands.start_storage_place is the way in. The transition sector decides when the look
changes and how it fades (SceneSource in transitions/api.py); core/SceneDraw.py decides what plays.
"""
import random
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Tuple

import core.TransitionBridge as TransitionBridge
from core.SceneBook import Scene, SceneBook
from core.SceneDraw import Effect, Look, Part, SceneDraw
from core.SceneGroups import center, members, share_out, zones_of
from core.SceneShape import OFF, rgb
from core.StoragePlaces import AUTO
from transitions.api import SHARP_TRANSITIONS, DrawnLook, MusicSnapshot, SceneSource, When, transition_places

LONGEST_MEMORY = 20
# A change in one of these does not need another look at once.
WITHOUT_NEW_LOOK = ("version", "name", "every", "on_drop", "on_section", "fades", "one_zone", "lead", "memory",
                    "repeat", "free", "settings")


def effects_of(segments: Any, places: Optional[Mapping[str, When]] = None) -> Dict[str, Effect]:
    """Every effect that this chandelier has, with what config/modes.json says of it. `places`: when each comes up."""
    names = {name for segment in segments for name in segment.modes}
    found = {}
    for room in (False, True):
        for profile in TransitionBridge.build_mode_profiles(global_only=room):
            if profile.name in names:
                found[profile.name] = Effect(profile.name, room, profile.dna[0], profile.tags, (places or {}).get(profile.name, When()))
    return found


def colors_of(owner: Any, scene: Dict[str, Any], book: SceneBook) -> List[str]:
    """Its colour lists that still exist."""
    own, curated = {i["id"] for i in book.items_of("color_lists")}, owner.mood.curated_palettes()
    return [c for c in scene["colors"] if c in own or c in curated]


def drawer(owner: Any, scene: Dict[str, Any], book: SceneBook, rng: Any = random) -> SceneDraw:
    """The scene, applied to the strips, the zones and the healthy effects of now."""
    scene = {**scene, "colors": colors_of(owner, scene, book)}
    segments, zones = owner.segments_list, zones_of(owner)
    everything = effects_of(segments, owner.when.effects)
    healthy = {name: e for name, e in everything.items() if name not in owner.broken_effects}
    shared = share_out([z["group"] for z in scene["zones"]], segments, zones)
    picked = [c for c in (book.item("combinations", i) for i in scene["combinations"]) if c is not None]
    saved = []
    for combination in picked:
        if combination["kind"] == "look":
            parts = [Part(group, strips, part["effect"]) for part, (group, strips) in
                     zip(combination["parts"], share_out([p["group"] for p in combination["parts"]], segments, zones))
                     if strips]
            lit = {strip for part in parts for strip in part.strips}
            dark = tuple(s.id for s in segments if s.id not in lit)
            saved.append((combination["name"], tuple(parts + ([Part("rest", dark, OFF)] if dark else []))))
    rules = [c for c in picked if c["kind"] == "rules"]
    named = {rule[key] for c in rules for rule in c["rules"] for key in ("a_on", "b_on")}
    return SceneDraw(
        scene, [(zone, strips) for zone, (_, strips) in zip(scene["zones"], shared) if strips], saved, rules,
        {s.id: center(s) for s in segments}, healthy,
        {group: frozenset(members(group, segments, zones)) for group in named if group}, rng)


def why_dark(draw: SceneDraw, scene: Dict[str, Any]) -> str:
    """Why no look can come out of this scene, "" when one can."""
    if any(draw.draw(whole=True) is not None for _ in range(3)):
        return ""
    if draw.kinds:
        return "No look can obey its rules. Leave out a combination, or allow more effects."
    if all(zone["lock"] == OFF for zone in scene["zones"]):
        return "Every zone is off."
    if not any(scene["shares"].values()):
        return "Every kind of look is at 0. Raise one of them."
    out = draw.kept_out.intersection((*scene["strip_effects"], *scene["room_effects"], *(z["lock"] for z in scene["zones"])))
    why = f" Kept out, because they flash or have their own colors: {', '.join(sorted(out))}." if out else ""
    return f"It has no effect to play on one of its zones. Allow more effects.{why}"


def permitted_fades(scene: Dict[str, Any]) -> Tuple[str, ...]:
    """The transitions it may use. Empty means all."""
    fades = tuple(scene["fades"])
    if scene["no_flash"]:
        soft = tuple(f for f in fades or transition_places() if f not in SHARP_TRANSITIONS)
        return soft or ("fade_in_out",)
    return fades


def fixed_effects(owner: Any) -> FrozenSet[str]:
    """The effects that the scene of this deck names itself: they are there whatever the music."""
    place = owner._storage_places.get(owner._storage_place)
    if isinstance(place, Scene):
        return frozenset(zone["lock"] for zone in place.shape["zones"] if zone["lock"])
    return frozenset(layer.effect for layer in getattr(place, "layers", ()) if layer.effect != AUTO)


class ScenePlayer:
    def __init__(self, owner: Any) -> None:
        self._owner = owner
        self.scene: Optional[Dict[str, Any]] = None
        self.look: Optional[Look] = None
        self._seen: List[Any] = []
        self._draw: Optional[SceneDraw] = None
        self._drawn_with: Tuple[Any, ...] = ()
        self._without = ""          # an effect that a person does not want in the next look
        self._took_colors = False
        self._with_settings: Tuple[str, ...] = ()

    @staticmethod
    def of(owner: Any) -> "ScenePlayer":
        """The player of a deck. For Mode_master, the one of the deck on stage."""
        owner = getattr(getattr(owner, "decks", None), "live", owner)
        player = getattr(owner, "_scene_player", None)
        if not isinstance(player, ScenePlayer):
            player = owner._scene_player = ScenePlayer(owner)
        return player

    def play(self, scene: Dict[str, Any], start: bool = True) -> str:
        """Play it from the next beat. Returns "", or why it cannot play; nothing has changed then."""
        draw = drawer(self._owner, scene, self._book)
        problem = why_dark(draw, scene)
        if problem:
            return problem
        if self.scene is None or self.scene["id"] != scene["id"]:
            self.look, self._seen = None, []
        self.scene, self._draw = scene, draw
        self._drawn_with = self._effects_now()
        self._set_colors(now=not start)
        self.apply_settings()
        self._owner.transitions.set_scene(SceneSource(
            draw=self._next, every=float(scene["every"]), on_drop=scene["on_drop"], on_section=scene["on_section"],
            techniques=permitted_fades(scene)), start=start)
        return ""

    def leave(self) -> None:
        """Another place takes the segments: give back what the scene had taken."""
        if self.scene is None:
            return
        self.scene = self._draw = self.look = None
        self._seen = []
        self.apply_settings()
        if self._took_colors:
            self._took_colors = False
            self._owner.mood.set_auto_scene(True)

    def refresh(self) -> str:
        """The scene, a combination, a colour list or a zone was changed: follow it. Returns why it cannot."""
        if self.scene is None or getattr(self._owner, "by_hand", None) is not None:
            return ""
        now = self._book.item("scenes", self.scene["id"])
        if now is None:
            return ""
        before = {k: v for k, v in self.scene.items() if k not in WITHOUT_NEW_LOOK}
        same = before == {k: v for k, v in now.items() if k not in WITHOUT_NEW_LOOK}
        stays = same and self.look is not None and drawer(self._owner, now, self._book).accepts(self.look)
        return self.play(now, start=not stays)

    def apply_settings(self) -> None:
        """The settings of the Effects page, then those of this scene over them."""
        own = self.scene["settings"] if self.scene is not None else {}
        usual = self._owner._get_effective_mode_settings()
        for effect in dict.fromkeys((*self._with_settings, *own)):
            for segment in self._owner.segments_list:
                segment.apply_mode_settings(effect, {**usual.get(effect, {}), **own.get(effect, {})})
        self._with_settings = tuple(own)

    # --- asked by the transition sector --------------------------------------------

    def _next(self, music: MusicSnapshot, whole: bool) -> Optional[DrawnLook]:
        if self._drawn_with != self._effects_now():     # an effect broke since, or has another place on the map
            self._drawn_with = self._effects_now()
            self._draw = drawer(self._owner, self.scene, self._book)
        on_stage = self.look if self.look is not None and self.shows_its_look() else None
        without, self._without = self._without, ""
        look = self._draw.draw(music.style, music.moment, on_stage, self._seen, whole=whole or on_stage is None, without=without)
        if look is None:
            return None
        self.look = look
        self._seen = [look.signature, *self._seen][:LONGEST_MEMORY]
        effects = look.effects
        colors = self.scene["colors"]
        return DrawnLook(modes={s.name: effects[s.id] for s in self._owner.segments_list if s.id in effects},
                         palette=random.choice(colors) if colors else "", is_partial=bool(look.zone))

    def leave_out(self, effect: str) -> str:
        """The next look comes without this effect. Returns "", or why it cannot."""
        if effect in fixed_effects(self._owner):
            return f"This scene always plays {effect}."
        place = self._owner._storage_places.get(self._owner._storage_place)
        if self._draw is not None:
            possible = any(self._draw.draw(whole=True, without=effect) is not None for _ in range(3))
        else:
            possible = not any(layer.allowed == (effect,) for layer in getattr(place, "layers", ()))
        if not possible:
            return f"This scene has nothing to play in place of {effect}."
        self._without = effect if self._draw is not None else ""
        return ""

    def shows_its_look(self) -> bool:
        """False when a person, a broken effect or a refused order put something else there."""
        effects = self.look.effects if self.look is not None else {}
        return all((s.target_mode_name if s.is_in_transition else s.activ_mode) == effects.get(s.id)
                   for s in self._owner.segments_list)

    # --- inside --------------------------------------------------------------------

    @property
    def _book(self) -> SceneBook:
        return self._owner._storage_places

    def _effects_now(self) -> Tuple[Any, ...]:
        return (self._owner.when.version, *self._owner.broken_effects.reasons)

    def _set_colors(self, now: bool) -> None:
        """`now`: ask for one of its lists at once, because the look on stage stays."""
        mood = self._owner.mood
        lists = {i["id"]: i["colors"] for i in self._book.items_of("color_lists")}
        colors = colors_of(self._owner, self.scene, self._book)
        self.scene = {**self.scene, "colors": colors}
        for name in colors:
            if name in lists:
                mood.define_palette(name, rgb(lists[name]))
        if colors:
            self._took_colors = True
            mood.set_auto_scene(False)
            if now and mood.get_status().target_palette not in colors:
                mood.request_palette(random.choice(colors))
        elif self._took_colors:
            self._took_colors = False
            mood.set_auto_scene(True)


def play_scene(owner: Any, scene: Scene, start: bool) -> str:
    return ScenePlayer.of(owner).play(scene.shape, start)
