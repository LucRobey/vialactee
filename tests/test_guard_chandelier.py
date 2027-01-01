"""Light Guard follows the chandelier that is open (light_guard/chandelier.py). The same with real
programs is in tools/chandelier_trial.py."""
import json
import time
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from config import chandeliers
from core.ChandelierCommands import example, one_strip
from core.SetupStore import SetupStore
from light_guard import patch_check
from light_guard.app_keeper import START_S, STUCK_S, AppKeeper
from light_guard.chandelier import Chandelier
from light_guard.connection import Changer, Connection
from light_guard.full_app import FullApp
from light_guard.lamp_patch import WrongPatch, fit, limits, read_patch, usual_patch, with_patch
from light_guard.light import Light
from light_guard.patch_desk import STRIP_SHOWN_S, PatchDesk
from light_guard.pictures import PictureReader, pack
from light_guard.settings import FILE, read_settings
from light_guard.wiring import Wiring

STRIPS = [785, 519]
SETTINGS = replace(read_settings(FILE), controller_ip="127.0.0.9", sync_to="nobody")


def nebula(strips=STRIPS, **changes):
    return read_patch({"controller": "nebula", "controller_ip": "127.0.0.9", "led": "ws2812b", "lamps": [785, 519],
                       "colour_order": "GRB", "numbering": 1, "universes": None, **changes}, strips)


# ---- the patch follows -------------------------------------------------------------------

@pytest.mark.parametrize("patch, strips, lamps", [
    (nebula(), [60], (60,)),                                # the strip of the test
    (nebula(lamps=[60, 0]), [100, 519], (100, 0)),          # an output that did not change keeps its number
    (nebula(), [549, 549], (549, 549)),
    (nebula(), [2000, 10], (1020, 10)),                     # not more than it takes: 6 universes of 170
    (nebula(), [60, 60, 60], (60, 60, 0)),                  # it has two outputs
    (nebula(universes=[3, 9]), [5, 5, 5], (5, 5, 0)),       # its universes do not fit any more
    (nebula(universes=[3, 9]), [5, 5], (5, 5)),
    (nebula(), [0, 60], (0, 60)),
])
def test_the_patch_fits_the_new_strips(patch, strips, lamps):
    fitted = fit(patch, strips, STRIPS)
    assert fitted.lamps == lamps and fitted.controller == "nebula" and fitted.colour_order == "GRB"
    assert fitted.universes == (patch.universes if len(strips) == 2 else None)
    Wiring(strips, with_patch(SETTINGS, fitted).first_universe, "GRB", list(fitted.lamps))


def test_no_led_on_the_outputs_that_the_controller_has():
    with pytest.raises(WrongPatch, match="outputs"):
        fit(nebula(), [0, 0, 60], STRIPS)


def test_lists_of_the_settings_file_that_are_for_another_chandelier():
    settings = replace(SETTINGS, connected_lamps=[180, 5], first_universe=[1, 5])
    assert usual_patch(settings, STRIPS).lamps == (180, 5)
    assert usual_patch(settings, [60]).lamps == (60,)
    assert usual_patch(settings, [200, 60, 60]).lamps == (180, 5, 0)
    assert limits(nebula()) == {"controller": "MADRIX NEBULA", "outputs": 2, "lamps": 1020}


def test_a_lamp_keeps_its_place_on_its_output():
    old, new = Wiring([3, 4], 1, connected=[2, 4]), Wiring([5, 2, 1], 1)
    assert new.places_in(old).tolist() == [0, 1, -1, -1, -1, 2, 3, -1]
    assert old.places_in(old).tolist() == [0, 1, 2, 3, 4, 5]


# ---- while the light goes on -------------------------------------------------------------

class Guard:
    """The light thread of light_guard/__main__.py, without a thread and without a network."""

    def __init__(self, settings, strips):
        self.connection = SimpleNamespace(settings=settings, wiring=Wiring(
            strips, settings.first_universe, settings.colour_order, settings.connected_lamps))
        self.light = Light(self.connection.wiring.lamps, [1, 2, 3], 30, 30)
        self.changes = 0

    def change(self, settings, check=None, strips=None):
        if strips is not None:
            self.changes += 1
        wiring = self.connection.wiring
        if strips is not None or settings != self.connection.settings:
            strips = strips or [785, 519]
            new = Wiring(strips, settings.first_universe, settings.colour_order, settings.connected_lamps)
            self.light.change_lamps(new.places_in(wiring))
            self.connection = SimpleNamespace(settings=settings, wiring=new)
        self.light.check = check(self.connection.wiring.connected_strips) if check else None
        return ""


@pytest.fixture
def show(tmp_path, monkeypatch):
    monkeypatch.setattr(chandeliers, "SETUPS", tmp_path)
    monkeypatch.setattr("light_guard.chandelier.LOOK_EVERY_S", 0)
    chandeliers.save_open("full")
    chandelier = Chandelier()
    patch = nebula()
    guard = Guard(with_patch(SETTINGS, patch), chandelier.sizes)
    desk = PatchDesk(guard, guard.light, SETTINGS, chandelier.sizes, tmp_path / "patch.kept", patch)
    app = FullApp(guard, chandelier.places, desk)
    waits = []
    keeper = SimpleNamespace(wait_for_new_app=lambda: waits.append(1))
    return SimpleNamespace(follow=lambda: chandelier.follow(desk, app, keeper), guard=guard, desk=desk, app=app,
                           waits=waits, file=tmp_path / "patch.kept")


def draw(strips, profile="chandelier-1"):
    SetupStore(profile).save("chandelier", chandeliers.read_section({"name": "Test", "strips": strips}))
    chandeliers.save_open(profile)


def test_light_guard_follows_the_drawing(show):
    assert show.follow() == "" and show.guard.changes == 0
    draw(one_strip())
    assert "60 LEDs" in show.follow()
    assert show.guard.connection.wiring.connected_strips == (60,)
    assert [strip["id"] for strip in show.app.strips()] == ["strip 1"]
    assert json.loads(show.file.read_text())["lamps"] == [60] and len(show.waits) == 1
    assert show.follow() == "" and show.guard.changes == 1

    draw([{**one_strip()[0], "angle": 90}])         # moved, not longer: only the preview changes
    assert show.follow() == "" and show.app.strips()[0]["dy"] == -1
    assert show.guard.changes == 1 and len(show.waits) == 2

    SetupStore("chandelier-1").save("scenes", [])   # nothing for us
    show.follow()
    assert len(show.waits) == 2
    draw(example(), "chandelier-2")
    show.follow()
    assert show.guard.connection.wiring.connected_strips == (549, 549)


def test_one_strip_is_shown_on_the_lamps(show, monkeypatch):
    draw([{**one_strip()[0], "id": "a", "lamps": 10}, {**one_strip()[0], "id": "b", "lamps": 5}])
    show.follow()
    assert show.app.show({"strip": "b"}) == ""
    lamps = np.asarray(show.guard.light.check).reshape(-1, 3)
    assert lamps[10].tolist() == [0, 255, 0] and lamps[14].tolist() == [255, 0, 0]
    assert not lamps[:10].any() and lamps[11:14].all()
    show.desk.forget_lost_phone()
    assert show.guard.light.check is not None
    late = time.perf_counter() + STRIP_SHOWN_S + 1
    monkeypatch.setattr(time, "perf_counter", lambda: late)
    show.desk.forget_lost_phone()
    assert show.guard.light.check is None
    for wrong in ({"strip": "c"}, {}, [], None, {"strip": ["b"]}):
        assert "not saved" in show.app.show(wrong)
    show.desk._trying = show.desk._saved
    assert "Sound and lamps" in show.app.show({"strip": "a"})


def test_the_changer_makes_the_new_wiring():
    light = Light(4, [1, 2, 3], 30, 30)
    changer = Changer([4])
    before = Connection(replace(SETTINGS, connected_lamps="all"), [4])
    try:
        assert not changer.must_wait(before, before.settings, 0.0, [4])
        after = changer.do(before, before.settings, light, patch_check.strip(0, 0, 6), [6])
        assert after.wiring.connected_strips == (6,) and len(light.check) == 18
        assert changer.must_wait(after, after.settings, time.perf_counter(), [7])
    finally:
        before.sender.close()


def test_the_old_app_is_not_heard_and_the_new_one_is():
    reader = PictureReader(2, 2.0)
    assert reader.read(next(pack(7, 0, bytes(6))), 0.0) is not None
    reader.change_lamps(3)
    assert reader.read(next(pack(7, 1, bytes(6))), 0.1) is None and reader.wrong_size == 2
    assert reader.read(next(pack(8, 0, bytes(9))), 0.2) == bytes(9) and reader.wrong_size is None


def test_the_new_app_gets_the_time_to_start(tmp_path):
    now = time.perf_counter()
    keeper = AppKeeper([], tmp_path, tmp_path, lambda: now, lambda: None)
    keeper._alive_at = now - 1
    assert not keeper._is_stuck(now) and keeper._is_stuck(now + STUCK_S + 1)
    keeper.wait_for_new_app()
    assert not keeper._is_stuck(now + START_S - 1) and keeper._is_stuck(now + START_S + 1)
