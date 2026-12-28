"""Any chandelier: its drawing (config/chandeliers.py), who plays what on it (utils/room.py), every effect
on invented ones, and what the Chandelier page asks (core/ChandelierCommands.py)."""
import asyncio
import json
import math
import random
from types import SimpleNamespace

import numpy as np
import pytest

from config import chandeliers
from config.chandeliers import ChandelierError, layout_of, read_section, strips_of
from core.ChandelierCommands import example, one_strip, suggested_zones
from core.CommandRouter import router
from core.EffectGuard import OFF
from core.Mode_master import Mode_master
from core.SetupStore import SetupStore
from modes.Mode import Mode
from tools.choreography_matrix import SyntheticListener, step_synthetic_music
from utils.room import Room, room_of


def section(*strips, name="Test", zones=()):
    keys = ("id", "lamps", "x", "y", "angle", "output")
    return read_section({"name": name, "strips": [dict(zip(keys, strip)) for strip in strips], "zones": list(zones)})


INVENTED = {
    "one lying strip": section(("a", 60, 0, 0, 0, 1)),
    "one standing strip, wired from the top": section(("a", 144, 0, 0, 270, 1)),
    "six strips, wired both ways": section(
        ("pole", 100, 100, 0, 270, 1), ("low", 60, 100, 100, 180, 1), ("top", 90, 40, 0, 0, 1),
        ("arm", 50, 200, 80, 135, 2), ("tube", 70, 220, 10, 270, 2), ("small", 9, 220, 80, 0, 4)),
    "a curtain": section(*((f"d{i}", 60 + 20 * (i % 3), 40 * i, 0, 270, 1 + i // 3) for i in range(9))),
    "shelves": section(*((f"b{i}", 100, 20 * (i % 2), 30 * i, 180 * (i % 2), 1) for i in range(7))),
    "two poles": section(("l", 80, 0, 80, 90, 1), ("r", 80, 60, 80, 90, 1)),
    "one LED": section(("a", 1, 0, 0, 0, 1)),
    "the example of the app": read_section({"name": "Example", "strips": example()}),
}


@pytest.fixture
def setups(tmp_path, monkeypatch):
    monkeypatch.setattr(chandeliers, "SETUPS", tmp_path)
    return tmp_path


def engine(profile, **more):
    infos = {"hardware_profile": profile, "HARDWARE_MODE": "simulation", "useMicrophone": False, **more}
    leds = [np.zeros((lamps, 3), np.int32) for lamps in chandeliers.outputs_of(chandeliers.load_layout(infos))]
    listener = SyntheticListener()
    listener.luminosite = listener.sensi = 1.0
    listener.sound_heard = True
    return Mode_master(listener, infos, *leds), leds


# ---- the drawing -------------------------------------------------------------------------

def test_the_drawings_of_the_app_come_back_from_a_section():
    for profile in chandeliers.BUILT_IN:
        layout = chandeliers.original(profile)
        again = layout_of(read_section(chandeliers.section_of(layout, "x")))
        shift = min(s["start"]["y"] - t["start"]["y"] for (_, s), (_, t) in zip(strips_of(layout), strips_of(again)))
        for (output, strip), (same_output, same) in zip(strips_of(layout), strips_of(again)):
            assert output == same_output
            for key in ("id", "name", "size", "step"):
                assert strip[key] == same[key]
            assert strip["orientation"] in (same["orientation"], "vertical_up")
            assert strip["start"]["y"] - same["start"]["y"] == shift


@pytest.mark.parametrize("name", INVENTED)
def test_each_led_is_at_the_right_place(name, setups):
    """The LED that the effect draws at a place is, on the wire, the one that hangs there."""
    drawn = INVENTED[name]
    SetupStore("chandelier-1").save("chandelier", drawn)
    mm, leds = engine("chandelier-1")
    assert [segment.id for segment in mm.segments_list] == [
        s["id"] for output in range(1, 17) for s in drawn["strips"] if s["output"] == output]
    on_the_wire = {}
    for strip in drawn["strips"]:
        first = on_the_wire.setdefault(strip["output"], [])
        turn = math.radians(strip["angle"])
        first += [(strip["x"] + i * math.cos(turn), strip["y"] - i * math.sin(turn)) for i in range(strip["lamps"])]
    shift = np.min([place for wire in on_the_wire.values() for place in wire], axis=0)
    for segment in mm.segments_list:
        output = next(s["output"] for s in drawn["strips"] if s["id"] == segment.id)
        real = np.array([on_the_wire[output][led] for led in segment.indexes])
        assert np.abs(real - shift - segment.coords_array).max() <= 1.01       # after its last LED, a strip goes on
        if segment.orientation == "vertical":
            assert len(real) == 1 or real[0][1] > real[-1][1]                  # from the floor up
        else:
            assert len(real) == 1 or real[0][0] < real[-1][0]                  # from the left


@pytest.mark.parametrize("change, text", [
    ({"strips": []}, "at least one strip"),
    ({"name": " "}, "needs a name"),
    ({"strips": [{**one_strip()[0], "lamps": 0}]}, "between 1 and 5000 LEDs"),
    ({"strips": [{**one_strip()[0], "lamps": 2.5}]}, "between 1 and 5000 LEDs"),
    ({"strips": [{**one_strip()[0], "output": 17}]}, "output"),
    ({"strips": [{**one_strip()[0], "x": float("nan")}]}, "place"),
    ({"strips": [{**one_strip()[0], "id": "Segment 1"}]}, "segment"),
    ({"strips": [{**one_strip()[0], "id": "<b>"}]}, "letters"),
    ({"strips": [{**one_strip()[0], "id": "All"}]}, "all"),
    ({"strips": [*one_strip(), {**one_strip()[0], "id": "Strip 1"}]}, "Two strips"),
    ({"strips": [{**one_strip()[0], "id": f"s {i}", "lamps": 5000} for i in range(5)]}, "20000"),
    ({"zones": [{"id": "z1", "name": "A", "strips": []}, {"id": "z2", "name": "a", "strips": []}]}, "Two zones"),
    ({"zones": [{"id": "one", "name": "A", "strips": []}]}, "Not understood"),
    ({"strips": "abc"}, "Not understood"),
])
def test_a_wrong_drawing_is_refused_with_a_sentence(change, text):
    with pytest.raises(ChandelierError, match=text):
        read_section({"name": "Test", "strips": one_strip(), "zones": [], **change})


def test_a_file_that_cannot_be_used_never_stops_the_show(setups):
    for content in ("{", "[]", '{"sections": []}', '{"sections": {"chandelier": {"strips": 3}}}'):
        (setups / "full.json").write_text(content, encoding="utf-8")
        assert chandeliers.load_layout({"hardware_profile": "full"}) == chandeliers.original("full")
    (setups / "open.txt").write_text("../../x", encoding="utf-8")
    assert chandeliers.open_id("small") == "small"
    (setups / "open.txt").write_text("chandelier-7", encoding="utf-8")       # its file is gone
    assert chandeliers.open_id("small") == "small"


def test_a_removed_zone_never_gives_its_id_to_another():
    drawn = section(("a", 5, 0, 0, 0, 1), zones=[{"id": "z4", "name": "A", "strips": ["a", "gone"]}])
    assert drawn["zones"][0]["strips"] == ["a"] and drawn["zones_made"] == 4
    assert read_section({**drawn, "zones": []})["zones_made"] == 4


# ---- who plays what ----------------------------------------------------------------------

def test_the_living_room_keeps_its_roles():
    cast = room_of("v1").cast
    assert cast.pillars == ("v1", "v2", "v3", "v4")
    assert set(cast.rungs) == {"h10", "h11", "h31", "h32"} and set(cast.canopy) == {"h00", "h20", "h30"}
    assert [p.key for p in cast.build] == ["v2", "v3", "h10", "h31", "v1", "v4", "h11", "h32", "h00", "h30", "h20"]
    assert set(cast.pairs) == {("v1", "v4"), ("v2", "v3"), ("h10", "h31"), ("h11", "h32"), ("h00", "h30")}


@pytest.mark.parametrize("name", INVENTED)
def test_every_chandelier_has_the_three_families(name):
    room = Room(layout_of(INVENTED[name]))
    cast = room.cast
    assert cast.families == (0, 1, 2) or name == "two poles"
    assert set(cast.by_strip) == {strip["id"].lower() for strip in INVENTED[name]["strips"]}
    assert len(cast.pillars) >= 3 or name == "one LED"
    assert all(pose <= set(cast.all) for density in cast.poses for pose in density)
    for strip in INVENTED[name]["strips"]:      # its parts cover it, each LED once
        cuts = sorted(part.slice(strip["lamps"]) for part in cast.by_strip[strip["id"].lower()])
        assert cuts[0][0] == 0 and cuts[-1][1] == strip["lamps"]
        assert all(a[1] == b[0] for a, b in zip(cuts, cuts[1:]))


# ---- every effect ------------------------------------------------------------------------

@pytest.mark.parametrize("name", INVENTED)
def test_every_effect_plays(name, setups):
    random.seed(3)
    np.random.seed(3)
    SetupStore("chandelier-1").save("chandelier", INVENTED[name])
    mm, leds = engine("chandelier-1")
    effects = sorted({effect for segment in mm.segments_list for effect in segment.modes} - {OFF})     # Off is dark on purpose
    assert len(effects) >= 29
    still = SimpleNamespace(state="STABLE")
    sound = np.array([1.0, 1.0, 1.0, 0.0], np.float32)
    for effect in effects:
        Mode.reset_mood_colors()
        for output in leds:
            output[:] = 0
        for segment in mm.segments_list:
            segment.is_in_transition = False
            segment.force_mode(effect)
        lit = set()
        for frame in range(4000):       # Mosaic and Tableaux change one thing per beat
            if frame > 150 and len(lit) == len(mm.segments_list):
                break
            step_synthetic_music(mm.listener, frame, sound)
            mm.listener.context.is_drop_impact = frame == 100
            for segment in mm.segments_list:
                segment.update(still, None)
                if np.asarray(segment.leds)[segment.indexes].any():
                    lit.add(segment.id)
        assert not mm.broken_effects.reasons, effect
        if name != "one LED":
            assert lit == {segment.id for segment in mm.segments_list}, f"{effect} leaves strips dark"


def test_the_places_that_come_with_the_app_start_on_all(setups):
    for name, drawn in INVENTED.items():
        SetupStore("chandelier-1")
        (setups / "chandelier-1.json").unlink(missing_ok=True)
        SetupStore("chandelier-1").save("chandelier", drawn)
        mm, _ = engine("chandelier-1")
        from core.PanelCommands import start_storage_place
        for place in mm._storage_places:
            problem = start_storage_place(mm, place)
            assert not problem or "No segment" in problem, (name, place, problem)


# ---- what the page asks ------------------------------------------------------------------

@pytest.fixture
def ask(setups):
    def of(profile="full", **more):
        mm, _ = engine(profile, **more)
        restarts = []

        async def restart():
            restarts.append(mm.hardware_profile)
        mm._restart_python_process_task = restart

        def do(action, **payload):
            async def turn():
                result = await router.dispatch(mm, {"page": "app", "action": action, "payload": payload})
                await asyncio.sleep(0)
                return result
            mm.pending_system_action = None
            return asyncio.run(turn())
        return SimpleNamespace(do=do, mm=mm, restarts=restarts)
    return of


def test_zones_change_at_once_and_strips_start_the_engine_again(ask):
    page = ask()
    drawn = page.do("chandelier")["chandelier"]
    drawn["zones"] = [{"id": "z1", "name": "Pillars", "color": "#ffb000", "start": True, "strips": ["v4", "v1"]}]
    assert page.do("chandelier_save", id="full", chandelier=drawn) == {"applied": True, "restart": False}
    assert page.mm.chandelier_zones() == drawn["zones"] and page.restarts == []
    assert "in the meantime" in page.do("chandelier_save", id="full", chandelier=drawn)["message"]

    drawn = page.do("chandelier")["chandelier"]
    drawn["strips"][0]["x"] += 5
    assert page.do("chandelier_save", id="full", chandelier=drawn) == {"applied": True, "restart": True}
    assert page.restarts == ["full"]
    assert ask().mm.chandelier_zones() == drawn["zones"]        # after the restart


def test_make_open_and_remove_a_chandelier(ask, setups):
    page = ask()
    assert page.do("chandelier_new", name="Bar", example=False)["applied"]
    assert chandeliers.open_id() == "chandelier-1" and page.restarts == ["full"]
    assert "this name" in page.do("chandelier_new", name="bar")["message"]
    assert page.do("chandelier_new", name="Club", example=True)["applied"]
    bar = ask("chandelier-1")
    found = {one["name"]: one for one in bar.do("chandelier")["list"]}
    assert found["Club"]["zones"] > 3 and found["Bar"]["open"] and found["Bar"]["lamps"] == 60
    assert "open" in bar.do("chandelier_remove", id="chandelier-1")["message"]
    assert "stays" in bar.do("chandelier_remove", id="full")["message"]
    assert bar.do("chandelier_remove", id="chandelier-2")["applied"]
    assert not bar.do("chandelier_open", id="chandelier-2")["applied"]
    assert list(setups.glob("chandelier-2.json.removed-*"))
    assert chandeliers.free_id() == "chandelier-3"
    assert bar.do("chandelier_open", id="small")["applied"] and chandeliers.open_id() == "small"


def test_a_profile_chosen_at_the_start_stays(ask):
    page = ask(profile_is_fixed=True)
    for action in ("chandelier_new", "chandelier_open"):
        assert "--profile" in page.do(action, name="x", id="small")["message"]


def test_suggested_zones_follow_the_positions(ask):
    page = ask()
    names = [zone["name"] for zone in suggested_zones(read_section({"name": "x", "strips": example()}))]
    assert names[:2] == ["Standing", "Top"] and "Left" in names
    assert suggested_zones(INVENTED["one lying strip"]) == []
    assert page.do("chandelier_check", name="x", strips=[])["why_not"]
    assert page.do("chandelier_check", name="x", strips=example())["suggested"]
    assert json.dumps(page.do("chandelier"))
