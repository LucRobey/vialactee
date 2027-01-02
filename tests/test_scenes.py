"""
tests/test_scenes.py - The scenes a person makes: core/SceneShape, SceneBook, SceneDraw, ScenePlay, SceneCommands.

The checks agreed with the owner, on the real Mode_master and segments:
1. Over one simulated hour, a scene never shows an effect that was refused, and a locked effect never moves.
2. An effect set to "often" comes out more than one set to "rarely".
3. After a restart, the scene is still there and identical.
"""
import asyncio
import collections
import json
import random

import numpy as np
import pytest

import core.PanelCommands as PanelCommands
import core.StoragePlaces as StoragePlaces
from core.EffectGuard import OFF
from core.SceneBook import SceneBook
from core.SceneCommands import scene_state
from core.SceneDraw import MIX, ROOM, SAVED
from core.ScenePlay import ScenePlayer, drawer, permitted_fades
from core.SceneShape import NUMBERS, check_combination, check_scene
from core.SetupStore import SetupError, SetupStore
from core.ShowKeeper import ShowKeeper
from core.WhenBook import WhenBook
from tests.test_storage_places import FPS, frame, make_mode_master, on_stage, settle, show
from transitions.api import SHARP_TRANSITIONS

UP, TOP = "orientation:vertical", "tier:canopy"
PILLARS = {"v1", "v2", "v3", "v4"}
CANOPY = {"h00", "h20", "h30"}
OTHERS = {"h10", "h11", "h31", "h32"}


def with_book(mm, folder):
    mm.setup = SetupStore("full", folder)
    mm._storage_places = SceneBook(mm.setup, StoragePlaces.load_places())
    mm.when = WhenBook(mm.setup)
    return mm


@pytest.fixture
def mm(tmp_path):
    return with_book(make_mode_master(), tmp_path)


def ask(mm, action, **payload):
    return asyncio.run(mm.process_instruction({"page": "app", "action": action, "payload": payload}))


def saved(mm, section="scene", **fields):
    answer = ask(mm, f"{section}_save", item=fields)
    assert answer["applied"], answer
    return answer["item"]


def groove(**fields):
    return {"name": "Friday groove", "every": 20, "on_drop": True, "on_section": True,
            "zones": [{"group": UP, "lock": "Power Bar"}, {"group": TOP}, {"group": "rest"}],
            "strip_effects": {"Rainbow": "often", "Middle Bar": "normal", "Shining Stars": "rarely", "Chromatic Chaser": "rarely"},
            "refused": {"Middle Bar": [TOP]}, **fields}


def play(mm, seconds, music, check=lambda: None):
    for _ in range(int(seconds * FPS)):
        frame(mm, next(music))
        check()


# ---- the agreed test ---------------------------------------------------------------

def test_one_hour_never_shows_a_refused_effect_and_a_lock_never_moves(mm):
    scene, music = saved(mm, **groove()), show(seed=1)
    assert ask(mm, "scene_play", id=scene["id"])["applied"]
    settle(mm, music, 9.0)
    looks = set()

    def check():
        assert on_stage(mm, PILLARS) == {"Power Bar"}
        assert on_stage(mm, CANOPY) <= {"Rainbow", "Shining Stars", "Chromatic Chaser"}
        assert on_stage(mm, OTHERS) <= {"Rainbow", "Middle Bar", "Shining Stars", "Chromatic Chaser"}
        looks.add(tuple(s.activ_mode for s in mm.segments_list))

    play(mm, 3600, music, check)
    assert len(looks) > 15


def test_often_comes_out_more_than_rarely(mm):
    often, rarely = ("Rainbow", "Middle Bar", "Power Bar"), ("Bary Rainbow", "Opposite Sides", "Metronome")
    scene = saved(mm, name="Chances", every=5, strip_effects={**dict.fromkeys(often, "often"), **dict.fromkeys(rarely, "rarely")})
    music, time_on = show(seed=2), collections.Counter()
    ask(mm, "scene_play", id=scene["id"])
    settle(mm, music, 9.0)
    play(mm, 3600, music, lambda: time_on.update(s.activ_mode for s in mm.segments_list))
    assert set(time_on) == {*often, *rarely}, "Rarely is not never"
    assert min(time_on[e] for e in often) > 2 * max(time_on[e] for e in rarely)


def test_after_a_restart_the_scene_is_identical_and_plays_again(mm, tmp_path):
    colors = saved(mm, "color_list", name="Club", colors=["#00f0ff", "#ff0080", "#3c00b4", "#0064ff"])
    rules = saved(mm, "combination", name="Zones differ", kind="rules", twice="never")
    scene = saved(mm, **groove(colors=[colors["id"]], combinations=[rules["id"]], settings={"Power Bar": {}}))
    memory = tmp_path / "memory"
    memory.mkdir()
    keeper, music = ShowKeeper(str(memory), mm), show(seed=3)
    ask(mm, "scene_play", id=scene["id"])
    settle(mm, music, 9.0)
    before = [s.activ_mode for s in mm.segments_list]
    (memory / "show.json").write_text(json.dumps(keeper._show()), encoding="utf-8")

    again = with_book(make_mode_master(), tmp_path)
    assert again._storage_places.items_of("scenes") == [scene]
    assert ShowKeeper(str(memory), again).restored
    assert again._storage_place == "Friday groove"
    assert [s.activ_mode for s in again.segments_list] == before
    assert again.mood.get_status().target_palette == colors["id"]
    settle(again, music, 60.0)
    assert on_stage(again, PILLARS) == {"Power Bar"}


# ---- the draw --------------------------------------------------------------------------

def draws(mm, scene, count=300, style="", moment=0, seed=0):
    draw, before, seen = drawer(mm, check_scene({"name": "x", **scene}), mm._storage_places, random.Random(seed)), None, []
    looks = []
    for _ in range(count):
        before = draw.draw(style, moment, before, seen)
        if before is None:
            break
        seen = [before.signature, *seen][:20]
        looks.append(before)
    return looks


FOUR = dict.fromkeys(("Rainbow", "Middle Bar", "Shining Stars", "Power Bar"), "normal")


def test_every_look_covers_every_strip_once(mm):
    everything = {s.id for s in mm.segments_list}
    for look in draws(mm, {"zones": [{"group": UP}, {"group": "half:left"}, {"group": "nowhere"}], "strip_effects": FOUR,
                           "room_effects": {"Mosaic": "normal"}}):
        strips = [i for p in look.parts for i in p.strips]
        assert sorted(strips) == sorted(everything)


def test_the_limit_of_effects_and_the_shares(mm):
    looks = draws(mm, {"zones": [{"group": UP}, {"group": TOP}], "strip_effects": FOUR, "room_effects": {"Mosaic": "normal"},
                       "max_effects": 2, "shares": {"mix": 25, "room": 75}}, 400)
    assert max(len(set(look.effects.values())) for look in looks) == 2
    assert 0.65 < sum(look.kind == ROOM for look in looks) / 400 < 0.85


def test_a_change_of_one_zone_leaves_the_others(mm):
    looks = draws(mm, {"zones": [{"group": UP}, {"group": TOP}], "strip_effects": FOUR, "one_zone": 100})
    for before, look in zip(looks, looks[1:]):
        if look.zone:
            assert {p for p in before.parts if p.group != look.zone} == {p for p in look.parts if p.group != look.zone}
    assert sum(bool(look.zone) for look in looks) > 200


def test_an_off_zone_stays_dark(mm):
    scene = saved(mm, name="Dark arms", zones=[{"group": UP, "lock": OFF}], strip_effects=FOUR)
    music = show(seed=4)
    ask(mm, "scene_play", id=scene["id"])
    settle(mm, music, 9.0)
    play(mm, 120, music, lambda: on_stage(mm, PILLARS) == {OFF} or pytest.fail("light on an Off zone"))
    pillar = next(s for s in mm.segments_list if s.id == "v1")
    pillar.rgb_list[:] = 200
    pillar.modes[OFF].rgb_list = pillar.rgb_list
    type(pillar.modes[OFF]).run(pillar.modes[OFF])
    assert not pillar.rgb_list.any()


@pytest.mark.parametrize("rule, broken", [
    (dict(a="x:Power Bar", verdict="never", b="x:Rainbow"), lambda e: {"Power Bar", "Rainbow"} <= e),
    (dict(a="x:Power Bar", verdict="always", b="x:Rainbow"), lambda e: "Power Bar" in e and "Rainbow" not in e),
    (dict(a="form:bar", verdict="never", b="form:sparkle"), lambda e: e & {"Power Bar", "Middle Bar"} and "Shining Stars" in e),
])
def test_never_and_always_are_never_broken(mm, rule, broken):
    zones = {"zones": [{"group": UP}, {"group": TOP}], "strip_effects": FOUR, "free": 50}
    assert any(broken(set(look.effects.values())) for look in draws(mm, zones))
    rules = saved(mm, "combination", name="Rules", kind="rules", rules=[rule])
    assert not any(broken(set(look.effects.values())) for look in draws(mm, {**zones, "combinations": [rules["id"]]}))


def test_rules_from_one_look_to_the_next_and_twice_and_must(mm):
    rules = saved(mm, "combination", name="Rules", kind="rules", twice="never", must="calm",
                  rules=[dict(a="x:Rainbow", verdict="never", b="x:Rainbow", when="next")])
    looks = draws(mm, {"zones": [{"group": UP}, {"group": TOP}], "strip_effects": FOUR, "combinations": [rules["id"]]})
    assert len(looks) == 300
    for before, look in zip(looks, looks[1:]):
        assert not {"Rainbow"} <= set(before.effects.values()) & set(look.effects.values())
    for look in looks:
        assert {"Rainbow", "Shining Stars"} & set(look.effects.values())
        zones = collections.defaultdict(set)
        for part in look.parts:
            zones[part.effect].add(part.group)
        assert all(len(groups) == 1 for groups in zones.values())


def test_a_saved_look_plays_as_it_was_saved(mm):
    look = saved(mm, "combination", name="Bars and stars", kind="look",
                 parts=[{"group": UP, "effect": "Power Bar"}, {"group": TOP, "effect": "Shining Stars"}])
    for drawn in draws(mm, {"combinations": [look["id"]], "shares": {"saved": 100}}, 5):
        assert drawn.kind == SAVED and drawn.name == "Bars and stars"
        assert {drawn.effects[i] for i in PILLARS} == {"Power Bar"} and {drawn.effects[i] for i in CANOPY} == {"Shining Stars"}
        assert {drawn.effects[i] for i in OTHERS} == {OFF}


def test_no_flash_leaves_out_what_flashes(mm):
    scene = {"strip_effects": dict.fromkeys(("Rainbow", "Hyper Strobe", "Metronome"), "often"), "no_flash": True}
    assert {e for look in draws(mm, scene, 50) for e in look.effects.values()} == {"Rainbow"}
    fades = permitted_fades(check_scene({"name": "x", **scene}))
    assert fades and not set(fades) & set(SHARP_TRANSITIONS)
    assert permitted_fades(check_scene({"name": "x", "no_flash": True, "fades": ["explosion"]})) == ("fade_in_out",)


def test_a_lock_on_an_effect_that_flashes_gives_way_to_no_flash(mm):
    scene = {"zones": [{"group": UP, "lock": "Hyper Strobe"}, {"group": "rest"}], "strip_effects": {"Middle Bar": "normal"}}
    assert {look.effects["v1"] for look in draws(mm, scene, 20)} == {"Hyper Strobe"}
    assert {look.effects["v1"] for look in draws(mm, {**scene, "no_flash": True}, 20)} == {"Middle Bar"}


def test_a_color_list_leaves_out_the_effects_with_their_own_colors(mm):
    own = {e["name"] for e in ask(mm, "scene_book")["effects"] if "color:own-hue" in e["tags"]}
    assert len(own) == 16
    look = saved(mm, "combination", name="Rainbows", kind="look", parts=[{"group": "rest", "effect": "Rainbow"}])
    scene = {**ask(mm, "scene_book")["blank"], "combinations": [look["id"]], "shares": {"mix": 40, "room": 30, "saved": 30}}
    scene["zones"] = [{"group": "rest"}]
    assert own & {e for one in draws(mm, scene, 200) for e in one.effects.values()}
    scene["colors"] = ["Solar Ember"]
    drawn = draws(mm, scene, 200)
    assert len(drawn) == 200 and not own & {e for one in drawn for e in one.effects.values()}
    locked = {"zones": [{"group": UP, "lock": "Rainbow"}, {"group": "rest"}], "strip_effects": {"Middle Bar": "normal"}}
    assert {one.effects["v1"] for one in draws(mm, {**locked, "colors": ["Solar Ember"]}, 20)} == {"Middle Bar"}
    assert {one.effects["v1"] for one in draws(mm, {**locked, "colors": ["a deleted list"]}, 20)} == {"Rainbow"}
    why = ask(mm, "scene_try", scene={"name": "x", "strip_effects": {"Rainbow": "normal"}, "colors": ["Solar Ember"]})["problem"]
    assert "Rainbow" in why and "own colors" in why


def test_the_draw_is_quick(mm):
    import time
    rules = saved(mm, "combination", name="Rules", kind="rules", twice="never", rules=[dict(a="party", verdict="always", b="calm")])
    scene = {**ask(mm, "scene_book")["blank"], "combinations": [rules["id"]]}
    start = time.perf_counter()
    count = len(draws(mm, scene, 200))
    assert (time.perf_counter() - start) / count < 0.010


# ---- on the stage --------------------------------------------------------------------------

def test_time_between_changes_fades_and_moments_of_the_music(mm):
    scene = saved(mm, **groove(every=60, on_drop=False, on_section=False, fades=["iris_open"], one_zone=0))
    music, orders = show(seed=5), []
    usual = mm.transitions.get_status().auto_interval
    ask(mm, "scene_play", id=scene["id"])
    apply = mm.transitions.update

    def listening(dt, snapshot):
        answer = apply(dt, snapshot)
        if answer is not None:
            orders.append((len(orders), answer))
        return answer

    mm.transitions.update = listening
    play(mm, 1200, music)
    assert 17 <= len(orders) <= 20      # 1,200 s: the first look, then one a minute, plus its fade
    assert {o.technique for _, order in orders for o in order.orders} == {"iris_open"}
    assert PanelCommands.start_storage_place(mm, "Free") == ""
    assert mm.transitions.get_status().auto_interval == usual


def test_colors_of_the_scene_then_the_music_again(mm):
    club = saved(mm, "color_list", name="Club", colors=["#010203", "#040506", "#070809", "#0a0b0c"])
    scene, music = saved(mm, **groove(colors=[club["id"]])), show(seed=6)
    ask(mm, "scene_play", id=scene["id"])
    settle(mm, music, 9.0)
    for _ in range(100):
        mm.mood.update(0.1, "GROOVE")
    assert np.array_equal(mm.mood.colors()[0], [1, 2, 3])
    ask(mm, "color_list_save", item={**club, "colors": ["#ffffff"] * 4})     # changed while it plays
    for _ in range(100):
        mm.mood.update(0.1, "DROP_IMPACT")
    assert np.array_equal(mm.mood.colors()[0], [255, 255, 255])
    ask(mm, "scene_play", id="place:Free")
    assert mm.mood.get_status().auto_scene
    assert club["id"] not in mm.mood.get_status().available_palettes


def test_a_change_saved_on_stage_shows_and_another_scene_never_does(mm):
    on, off = saved(mm, **groove()), saved(mm, name="Not on stage", strip_effects=FOUR)
    music = show(seed=7)
    ask(mm, "scene_play", id=on["id"])
    settle(mm, music, 9.0)
    look = [s.activ_mode for s in mm.segments_list]
    saved(mm, **{**off, "strip_effects": {"Rainbow": "often"}})
    on = saved(mm, **{**on, "name": "Saturday", "every": 300, "on_drop": False, "on_section": False})
    assert mm._storage_place == "Saturday" and scene_state(mm)["scene"] == on["id"]
    settle(mm, music, 9.0)
    assert [s.activ_mode for s in mm.segments_list] == look, "a new name or time changes no light"
    on["zones"][0]["lock"] = "Rainbow"
    on = saved(mm, **on)
    settle(mm, music, 9.0)
    assert on_stage(mm, PILLARS) == {"Rainbow"}
    answer = ask(mm, "scene_save", item={**on, "strip_effects": {}, "room_effects": {}})
    assert answer["applied"] and "keeps the scene" in answer["warning"]
    settle(mm, music, 9.0)
    assert on_stage(mm, PILLARS) == {"Rainbow"}


def test_from_a_room_effect_to_a_scene_and_back(mm):
    scene, music = saved(mm, **groove()), show(seed=8)
    for name, allowed in (("Room Effects", None), ("Friday groove", {"Power Bar", "Rainbow", "Middle Bar", "Shining Stars", "Chromatic Chaser"}),
                          ("Four Effects", {"Rainbow", "Shining Stars", "Middle Bar", "Extending Waves"}), ("Friday groove", None), ("Room Effects", None)):
        assert PanelCommands.start_storage_place(mm, name) == ""
        settle(mm, music, 9.0)
        assert mm._storage_place == name
        assert allowed is None or on_stage(mm) <= allowed
    assert ScenePlayer.of(mm).scene is None and scene["id"] not in scene_state(mm)["scene"]


def test_a_broken_effect_leaves_the_draws(mm):
    scene, music = saved(mm, name="Two", strip_effects=dict.fromkeys(("Rainbow", "Middle Bar"), "often"), every=5), show(seed=9)
    ask(mm, "scene_play", id=scene["id"])
    settle(mm, music, 9.0)
    mm.broken_effects.add("Middle Bar", "a strip", "test")
    settle(mm, music, 60.0)
    play(mm, 300, music, lambda: on_stage(mm) == {"Rainbow"} or pytest.fail(str(on_stage(mm))))


# ---- saving ----------------------------------------------------------------------------------

def test_what_is_refused_says_why(mm):
    scene = saved(mm, **groove())
    for fields, word in (({"name": " "}, "name"), ({"name": "friday GROOVE"}, "Another scene"), ({"name": "Free"}, "Another scene"),
                         ({"every": 2}, "between"), ({"every": float("nan")}, "between"), ({"name": "z", "zones": [{"group": UP, "lock": "Mosaic"}]}, "Mosaic"),
                         ({"name": "z", "zones": [{"group": UP}, {"group": UP}]}, "twice"), ({"strip_effects": {"Rainbow": "maybe"}}, "Rainbow")):
        answer = ask(mm, "scene_save", item=groove(**fields))
        assert not answer["applied"] and word in answer["message"], answer
    assert ask(mm, "scene_save", item=scene)["applied"]
    assert "Another screen" in ask(mm, "scene_save", item=scene)["message"]     # made from the version before
    assert not ask(mm, "scene_save", item=[1])["applied"]
    assert not ask(mm, "scene_save")["applied"]
    assert "0" in ask(mm, "scene_try", scene=groove(zones=[], shares={}))["problem"]


def test_delete(mm):
    look = saved(mm, "combination", name="Look", kind="look", parts=[{"group": "rest", "effect": "Rainbow"}])
    scene = saved(mm, **groove(combinations=[look["id"]]))
    ask(mm, "scene_play", id=scene["id"])
    assert "on stage" in ask(mm, "scene_delete", id=scene["id"])["message"]
    assert ask(mm, "combination_delete", id=look["id"])["applied"]
    assert mm._storage_places.item("scenes", scene["id"])["combinations"] == []
    assert ask(mm, "scene_save", item=scene)["applied"], "a page that still names it can save"
    ask(mm, "scene_play", id="place:Free")
    settle(mm, show(seed=4))
    assert mm.decks.hidden._storage_place == "Friday groove"
    assert ask(mm, "scene_delete", id=scene["id"])["applied"]
    assert "Friday groove" not in mm._storage_places and mm._storage_places.find(scene["id"]) is None
    assert mm.decks.hidden._storage_place == "Free"
    assert not ask(mm, "scene_play", id=scene["id"])["applied"]


def test_a_strange_file_never_stops_the_show_and_is_kept(mm, tmp_path):
    good = saved(mm, **groove())
    strange = [{"id": "s-1", "name": 4}, "?", {**good, "name": "Same id"}]
    mm.setup.save("scenes", [*strange, good])
    book = SceneBook(SetupStore("full", tmp_path), StoragePlaces.load_places())
    assert [s["name"] for s in book.items_of("scenes")] == ["Same id"]
    book.save("scenes", {"name": "New"})
    assert SetupStore("full", tmp_path).get("scenes")[:2] == strange[:2]
    mm.setup.save("scenes", "?")
    assert SceneBook(mm.setup, {}).items_of("scenes") == []


def test_the_shape_in_the_contract_is_the_one_of_the_code():
    import re
    from pathlib import Path
    text = (Path(__file__).parents[1] / "docs/contracts/app_contract.md").read_text(encoding="utf-8")
    text = text[text.index("## 5. The shape of a scene"):text.index("## 6.")]
    scene, combinations = re.findall(r"```json\n(.*?)```", text, re.S)
    example = json.loads(scene)
    assert check_scene(example) == example
    assert set(NUMBERS) <= set(example)
    for line in re.split(r"\n(?=\{)", combinations.strip()):
        assert check_combination(json.loads(line)) == json.loads(line)


# ---- the pages ------------------------------------------------------------------------------------

def test_the_book_has_all_that_the_pages_show(mm):
    book = ask(mm, "scene_book")
    json.dumps(book)
    assert check_scene(book["blank"]) == book["blank"]
    assert [z["group"] for z in book["blank"]["zones"]] == [UP, TOP, "rest"]
    names = {e["name"] for e in book["effects"]}
    assert len(names) == 38 and OFF not in names
    assert {g["name"] for g in book["groups"]} == {"Standing", "Top", "Middle", "Low", "Lying", "Left", "Right", "Outer", "Inner"}


def test_a_place_of_the_app_can_be_copied(mm):
    copies = {p["name"]: p["copy"] for p in ask(mm, "scene_book")["app_places"]}
    assert set(copies["Four Effects"]["strip_effects"]) == {"Rainbow", "Shining Stars", "Middle Bar", "Extending Waves"}
    assert not copies["Four Effects"]["room_effects"]
    assert [(z["group"], z["lock"]) for z in copies["Metronome Pillars"]["zones"]] == [(UP, "Metronome"), ("rest", None)]
    for name, copy in copies.items():
        assert copy["name"] == f"{name} copy"
        assert saved(mm, **copy)["id"]


def test_try_a_scene_leaves_the_stage_alone(mm):
    before = [(s.activ_mode, s.target_mode_name) for s in mm.segments_list], mm.setup.revision
    answer = ask(mm, "scene_try", scene=groove())
    assert answer["drawn"] == 200 and answer["different"] > 5 and len(answer["looks"]) == 6
    assert set(answer["effects"]) == {"Power Bar", "Rainbow", "Middle Bar", "Shining Stars", "Chromatic Chaser"}
    assert ([(s.activ_mode, s.target_mode_name) for s in mm.segments_list], mm.setup.revision) == before


def test_settings_of_the_effects_page_and_of_a_scene(mm):
    mm._persist_app_config_value = lambda key, value: mm.infos.__setitem__(key, value)
    effect, key = next((e["name"], s["key"]) for e in ask(mm, "scene_book")["effects"] for s in e["settings"]
                       if s["valueType"] == "number" and not e["room"])
    descriptor = mm._get_mode_setting_descriptor(effect, key)
    low, high = descriptor["min"], descriptor["max"]

    def value():
        return mm.segments_list[0].modes[effect].export_settings()[key]

    usual = value()
    scene = saved(mm, name="Own values", strip_effects={effect: "often"}, settings={effect: {key: high}})
    ask(mm, "scene_play", id=scene["id"])
    assert value() == high
    assert ask(mm, "effect_setting", effect=effect, key=key, value=low)["applied"]
    assert value() == high, "the scene keeps its own"
    settle(mm, show(seed=5), 3.0)       # the fade of the desk ends
    ask(mm, "scene_play", id="place:Free")
    assert value() == low
    assert ask(mm, "effect_factory", effect=effect)["applied"]
    assert value() == usual
    assert not ask(mm, "effect_setting", effect=effect, key="nothing", value=1)["applied"]


def test_the_look_on_stage_can_be_saved(mm):
    scene, music = saved(mm, **groove()), show(seed=10)
    ask(mm, "scene_play", id=scene["id"])
    settle(mm, music, 9.0)
    now = ask(mm, "look_now")
    assert now["kind"] == MIX
    assert {i: p["effect"] for p in now["parts"] for i in p["strips"]} == {s.id: s.activ_mode for s in mm.segments_list}
    ask(mm, "scene_play", id="place:Room Effects")
    settle(mm, music, 9.0)
    assert ask(mm, "look_now")["kind"] == "room"
