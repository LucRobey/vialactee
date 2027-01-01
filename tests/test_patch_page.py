"""The LED output of the page Sound and lamps: which patches are good, where they are kept, and changing them live.

The same with real programs, and all 30 colour orders, is in tools/patch_trial.py.
"""
import json
import threading
import time
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import MagicMock
from unittest.mock import patch as replaced

import numpy as np
import pytest

from light_guard import artnet, patch_check, search
from light_guard.answers import ANSWER_START
from light_guard.connection import Changer, Connection
from light_guard.flash_limit import FlashLimit
from light_guard.lamp_patch import (WrongPatch, first_universes, order_seen, read_patch,
                                    saved_patch, table, usual_patch, with_patch)
from light_guard.light import Light
from light_guard.page import page_server
from light_guard.patch_desk import PHONE_LOST_S, PatchDesk
from light_guard.patch_lists import CONTROLLERS, LEDS
from light_guard.settings import FILE, read_settings
from light_guard.wiring import Wiring, is_colour_order

STRIPS = [785, 519]


def nebula(**changes):
    return {"controller": "nebula", "controller_ip": "10.77.64.86", "led": "ws2812b",
            "lamps": [300, 200], "colour_order": "GRB", "numbering": 0, "universes": None,
            **changes}


# ---- which patches are good --------------------------------------------------------

@pytest.mark.parametrize("change, firsts", [
    ({}, [0, 4]), ({"numbering": 1}, [1, 5]),
    ({"lamps": [681, 5]}, [0, 6]),          # more than 4 universes: 6 for each port
    ({"led": "sk6812w", "colour_order": "GRBW", "lamps": [512, 5]}, [0, 4]),
    ({"universes": [3, 9]}, [3, 9]),
    ({"controller": "other", "numbering": 1}, [1, 3]),
])
def test_first_universe_of_each_output(change, firsts):
    assert first_universes(read_patch(nebula(**change), STRIPS)) == firsts


def test_what_to_write_on_the_controllers_page():
    assert table(read_patch(nebula(lamps=[171, 0]), STRIPS)) == [
        {"output": 1, "lamps": 171, "first": 0, "last": 1}]


@pytest.mark.parametrize("change", [
    {"lamps": [0, 0]}, {"lamps": [786, 0]}, {"lamps": [5]}, {"lamps": "55"}, {"lamps": 5},
    {"lamps": [True, 5]}, {"lamps": [5.0, 5]}, {"controller_ip": "x"}, {"controller_ip": 5},
    {"controller_ip": "224.0.0.1"}, {"controller_ip": "0.0.0.0"}, {"controller": []},
    {"led": None}, {"colour_order": "RGBW"}, {"colour_order": 3}, {"numbering": 2},
    {"universes": [1, 2]}, {"universes": [1]}, {"universes": [-1, 9]}, {"more": 1},
    {"controller": "eurolite"},
])
def test_wrong_patches_are_refused(change):
    with pytest.raises(WrongPatch):
        read_patch(nebula(**change), STRIPS)


def test_the_first_universe_when_a_controller_is_chosen():
    assert {key: c.numbering for key, c in CONTROLLERS.items()} == {
        "nebula": 0, "pixlite": 1, "eurolite": 1, "other": 1, "simulated": 1}


def test_a_saved_choice_keeps_its_first_universe(tmp_path):
    for numbering in (0, 1):
        file = tmp_path / "patch.json"
        file.write_text(json.dumps(nebula(numbering=numbering)), encoding="utf-8")
        assert first_universes(saved_patch(file, STRIPS)) == [numbering, numbering + 4]


def test_lists_are_good():
    assert all(is_colour_order(order) for _, order in LEDS.values())
    assert all(c.outputs and c.most_per_output <= c.most for c in CONTROLLERS.values())


@pytest.mark.parametrize("change", [
    {}, {"first_universe": 0}, {"first_universe": 5}, {"first_universe": [2, 9]},
    {"connected_lamps": [180]}, {"colour_order": "GRBW"},
])
def test_without_a_saved_patch_the_page_starts_from_the_file(tmp_path, change):
    file = tmp_path / "settings.json"
    file.write_text(json.dumps({**json.loads(FILE.read_text(encoding="utf-8")), **change}))
    settings = read_settings(file)
    if change.get("connected_lamps"):
        settings = replace(settings, connected_lamps=[180, 0])
    same = with_patch(settings, usual_patch(settings, STRIPS))
    lamps = STRIPS if settings.connected_lamps == "all" else settings.connected_lamps
    before, after = (Wiring(STRIPS, s.first_universe, s.colour_order, lamps)
                     for s in (settings, same))
    assert after.addresses == before.addresses and same.colour_order == settings.colour_order
    read_patch(usual_patch(settings, STRIPS).as_dict(), STRIPS)


def test_two_outputs_never_share_a_universe():
    assert artnet.patch([200, 5], [1, 5]) == [(1, 0, 510), (2, 510, 600), (5, 600, 615)]
    with pytest.raises(ValueError):
        artnet.patch([200, 5], [1, 2])


def test_the_order_is_what_was_seen():
    patch = read_patch(nebula(), STRIPS)
    assert order_seen(patch, "BRG").colour_order == "BRG"
    for seen in ("RRB", "RG", None, "RGBW"):
        with pytest.raises(WrongPatch):
            order_seen(patch, seen)


def test_check_pictures():
    lamps = patch_check.ends(1)((3, 2)).reshape(-1, 3)
    assert lamps.tolist() == [[0] * 3] * 3 + [[0, 255, 0], [255, 0, 0]]
    assert patch_check.ends(0)((1, 0)).tolist() == [0, 255, 0]
    white = patch_check.one_colour("W")((1, 0)).astype(np.uint8).tobytes()
    assert Wiring([1], 1, "GRBW").to_controller(white) == bytes([0, 0, 0, 255])


# ---- changing it while the light goes on -----------------------------------------------

def test_lamps_that_are_left_go_dark():
    with replaced("light_guard.artnet.socket.socket") as socket_class:
        settings = with_patch(read_settings(), read_patch(nebula(lamps=[300, 9]), STRIPS))
        old = Connection(settings, STRIPS)
        sent = socket_class.return_value.sendto
        old.sender.send(bytes([9]) * 309 * 3)
        light = Light(309, [1, 2, 3], 30, 30)
        fewer = replace(settings, connected_lamps=[100, 0])
        new = Changer(STRIPS).do(old, fewer, light, None)
        assert new.sender.sock is old.sender.sock and new.sender.answers is old.sender.answers
        sent.reset_mock()
        new.sender.send(bytes([7]) * 300)
        got = {c.args[0][14]: c.args[0][18:] for c in sent.call_args_list}
        assert got == {0: bytes([7]) * 300 + bytes(212), 1: bytes(512), 4: bytes(512)}
        assert sent.call_args_list[0].args[0][12] == 2     # the numbers go on
        elsewhere = replace(settings, controller_ip="10.0.0.9")
        sent.reset_mock()
        Changer(STRIPS).do(new, elsewhere, light, None)
        assert {c.args[1][0] for c in sent.call_args_list} == {"10.77.64.86"}
        assert not any(any(c.args[0][18:]) for c in sent.call_args_list)


def test_a_change_that_fails_changes_nothing():
    with replaced("light_guard.artnet.socket.socket"):
        old = Connection(read_settings(), STRIPS)
        light = Light(1304, [1, 2, 3], 30, 30)
        before = light.at(0)
        with replaced("light_guard.connection.artnet.own_address_towards",
                      side_effect=OSError("no network")), pytest.raises(OSError):
            Changer(STRIPS).do(old, replace(read_settings(), controller_ip="10.0.0.9"),
                               light, patch_check.one_colour("R"))
        assert light.at(0.02) == before and light.check is None


def test_other_lamps_do_not_make_the_flash_limit_forget():
    limit = FlashLimit(4)
    dark, bright = np.zeros(12, np.float32), np.full(12, 255, np.float32)
    now = 0.0
    for _ in range(3):
        for light in (dark, bright):
            now += 0.03
            limit.limit(light, now, 255)
    limit.limit(dark, now + 0.03, 255)
    assert limit.limit(bright, now + 0.06, 255).max() < 30
    limit.change_lamps(np.array([-1, 0, 1, 2, 3, -1]))
    after = limit.limit(np.full(18, 255, np.float32), now + 0.09, 255)
    assert after[3:15].max() < 30 and after.mean() < 30
    assert limit.limit(np.full(18, 255, np.float32), now + 2, 255).min() == 255


# ---- the page's side ----------------------------------------------------------------------

class Guard:
    def __init__(self, light):
        self.light = light
        self.asked = []
        self.why_not = ""

    def change(self, settings, check=None, strips=None):
        if not self.why_not:
            self.asked.append(settings)
            self.light.check = check and check(tuple(settings.connected_lamps))
        return self.why_not

    def lamps_answer(self, now):
        return True


@pytest.fixture
def desk(tmp_path):
    light = Light(4, [1, 2, 3], 30, 30)
    guard = Guard(light)
    made = PatchDesk(guard, light, read_settings(), STRIPS, tmp_path / "patch.json")
    return SimpleNamespace(do=made.do, guard=guard, light=light, desk=made,
                           file=tmp_path / "patch.json")


def test_only_keep_writes_the_file(desk):
    answer = desk.do({"action": "try", "patch": nebula(), "show": "R"})
    assert answer["why_not"] == "" and answer["state"]["trying"] is True
    assert desk.light.check is not None and not desk.file.exists()
    answer = desk.do({"action": "keep", "patch": nebula()})
    assert (answer["why_not"], answer["state"]["trying"]) == ("", False)
    assert desk.light.check is None
    assert saved_patch(desk.file, STRIPS) == read_patch(nebula(), STRIPS)


def test_cancel_and_a_lost_phone_bring_the_old_patch_back(desk):
    desk.do({"action": "keep", "patch": nebula()})
    for end in (lambda: desk.do({"action": "cancel"}), desk.desk.forget_lost_phone):
        desk.do({"action": "try", "patch": nebula(lamps=[9, 0]), "show": 0})
        desk.desk.forget_lost_phone()
        assert desk.light.check is not None         # not yet
        with replaced("light_guard.patch_desk.time.perf_counter",
                      return_value=time.perf_counter() + PHONE_LOST_S + 1):
            end()
        assert desk.light.check is None
        assert desk.guard.asked[-1].connected_lamps == [300, 200]


def test_only_the_screen_that_checks_keeps_the_check_alive(desk):
    desk.do({"action": "try", "patch": nebula(), "show": "R"})
    later = time.perf_counter() + PHONE_LOST_S + 1
    with replaced("light_guard.patch_desk.time.perf_counter", return_value=later):
        desk.do({"action": "here"})
        desk.desk.forget_lost_phone()
        assert desk.light.check is not None
    with replaced("light_guard.patch_desk.time.perf_counter", return_value=later + PHONE_LOST_S + 1):
        desk.desk.state()                               # another screen that only looks
        desk.do({"action": "look", "patch": nebula()})
        desk.desk.forget_lost_phone()
    assert desk.light.check is None


def test_the_saved_patch_is_told_during_a_check(desk):
    desk.do({"action": "keep", "patch": nebula()})
    state = desk.do({"action": "try", "patch": nebula(lamps=[9, 0]), "show": 0})["state"]
    assert (state["patch"]["lamps"], state["kept"]["lamps"]) == ((9, 0), (300, 200))


def test_simulated_lamps_never_reach_the_network(desk):
    simulated = nebula(controller="simulated", controller_ip="127.0.0.2")
    assert "simulated" in desk.do({"action": "keep", "patch": {**simulated, "controller_ip": "10.0.0.20"}})["why_not"]
    assert desk.do({"action": "keep", "patch": simulated})["why_not"] == "" and desk.desk.simulated
    desk.do({"action": "keep", "patch": nebula()})
    assert not desk.desk.simulated


def test_a_patch_that_cannot_be_saved_is_not_used(desk):
    with replaced("light_guard.patch_desk.show_memory.write", return_value=False):
        answer = desk.do({"action": "keep", "patch": nebula()})
    assert "saved" in answer["why_not"] and answer["state"]["saved"] is False
    assert desk.guard.asked[-1].connected_lamps == STRIPS


@pytest.mark.parametrize("wish", [
    [], {}, {"action": "x", "patch": nebula()}, {"action": "try", "patch": nebula()},
    {"action": "try", "patch": nebula(), "show": "W"}, {"action": "try", "show": "R"},
    {"action": "try", "patch": nebula(), "show": 2}, {"action": "try", "patch": nebula(), "show": ""},
    {"action": "try", "patch": nebula(lamps=[5, 0]), "show": 1}, {"action": "keep", "x": 1},
])
def test_strange_wishes_do_nothing(desk, wish):
    assert desk.do(wish)["why_not"]
    assert desk.guard.asked == [] and not desk.file.exists()


def test_the_page_needs_the_pin(desk, tmp_path):
    import http.client

    from light_guard.pin import Pin
    server = page_server(MagicMock(), Pin(tmp_path / "pin.json"), 0, "127.0.0.1", desk.desk)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    try:
        def call(method, path, body=None):
            phone = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            phone.request(method, path, body, {"Content-Type": "application/json"})
            answer = phone.getresponse()
            answer.read()
            phone.close()
            return answer.status
        assert [call("GET", path) for path in ("/patch", "/shared.css", "/shared.js")] == [302, 200, 200]
        assert [call("GET", path) for path in ("/patch/state", "/patch/lists")] == [401] * 2
        assert call("POST", "/patch/do", json.dumps({"action": "keep", "patch": nebula()})) == 401
        assert call("GET", "/../config/page_pin.json") == 404
    finally:
        server.shutdown()
        server.server_close()
    assert not desk.file.exists()


def test_search_reads_the_name_of_each_controller():
    message = ANSWER_START + bytes(16) + b"NEBULA <b>\x01\xff".ljust(18, b"\0") + bytes(200)
    assert search.name_of(message) == "NEBULA <b>"
    assert search.name_of(ANSWER_START) == ""
    sender = SimpleNamespace(send_from="127.0.0.1", answers=SimpleNamespace(found={}))
    with replaced("light_guard.search.own_addresses", return_value=[]):
        threading.Timer(0.02, sender.answers.found.update, [{"10.0.0.7": message}]).start()
        assert search.search(sender, 0.1) == {"10.0.0.7": "NEBULA <b>"}
