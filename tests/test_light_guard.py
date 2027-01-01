"""Light Guard (light_guard/) decides the right light and sends correct Art-Net.

The messages are judged by the fake controller. The same checks with real
programs, keys and a killed app are in tools/light_guard_trial.py.
"""
import ast
import json
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from light_guard import artnet, lamp_test
from light_guard.__main__ import press
from light_guard.light import Light
from light_guard.pictures import GUARD_ADDRESS, PictureReader, pack
from light_guard.settings import FILE, WrongSettings, read_settings, strip_sizes
from light_guard.wiring import Wiring

ROOT = Path(__file__).resolve().parents[1]
FOLDER = str(ROOT / "tools" / "fake_controller")
sys.path.insert(0, FOLDER)
try:
    from controller import Controller
finally:
    sys.path.remove(FOLDER)

LAMPS = 4
RED = bytes([255, 0, 0]) * LAMPS
BLUE = bytes([0, 0, 255]) * LAMPS
PLAIN = [100, 60, 20]
TICK = 0.025


def light(**changes):
    return Light(LAMPS, **{"plain_light": PLAIN, "brightness": 100,
                           "brightness_limit": 100, **changes})


def lamp(light, now):
    return tuple(light.at(now)[:3])


def play(light, start, end, picture=RED):
    """Run the clock. The app plays at every tick, or not at all if no picture."""
    for now in np.arange(start, end, TICK):
        if picture:
            light.new_picture(picture, now)
        light.at(now)


# ---- what the lamps show -------------------------------------------------------

def test_plain_light_before_the_app_ever_starts():
    assert lamp(light(), 0) == tuple(PLAIN)


def test_app_stops_then_hold_then_fade_to_plain():
    guard = light()
    play(guard, 0, 5)
    play(guard, 5, 6.9, picture=None)
    assert lamp(guard, 6.9) == (255, 0, 0)
    reds = []
    for now in np.arange(6.95, 10.2, TICK):
        reds.append(lamp(guard, now)[0])
    assert reds == sorted(reds, reverse=True)
    assert max(a - b for a, b in zip(reds, reds[1:])) <= 3      # no jump
    assert lamp(guard, 10.2) == tuple(PLAIN)


def test_short_silence_of_the_app_is_not_seen():
    guard = light()
    play(guard, 0, 5)
    play(guard, 5, 6.5, picture=None)
    guard.new_picture(BLUE, 6.5)
    assert lamp(guard, 6.5) == (0, 0, 255)


def test_show_comes_back_softly():
    guard = light()
    play(guard, 0, 3, picture=None)
    guard.new_picture(RED, 3)
    assert lamp(guard, 3)[0] < 110
    play(guard, 3, 4.1)
    assert lamp(guard, 4.1) == (255, 0, 0)


def test_blackout_wins_over_everything_until_plain_light_is_asked():
    guard = light()
    play(guard, 0, 2)
    press("p", guard)
    press("b", guard)
    assert not any(guard.at(2))
    press("t", guard)
    assert not any(guard.at(3))
    press("t", guard)
    play(guard, 3, 9, picture=None)
    assert not any(guard.at(9))
    press("p", guard)
    assert lamp(guard, 9.1) == tuple(PLAIN) and not guard.blackout


def test_plain_light_key_and_back():
    guard = light()
    play(guard, 0, 2)
    press("p", guard)
    play(guard, 2, 3.1)
    assert lamp(guard, 3.1) == tuple(PLAIN)
    press("p", guard)
    play(guard, 3.1, 4.2)
    assert lamp(guard, 4.2) == (255, 0, 0)


@pytest.mark.parametrize("asked", [30, 31, 100])
def test_brightness_never_passes_its_limit(asked):
    guard = light(brightness=asked, brightness_limit=30)
    play(guard, 0, 2, picture=bytes([255]) * LAMPS * 3)
    for _ in range(30):
        press("+", guard)
    assert max(guard.at(2)) == 76       # 30% of 255 is 76.5


def test_brightness_keys():
    guard = light(brightness=20)
    press("-", guard)
    assert guard.brightness == 15
    for _ in range(9):
        press("-", guard)
    assert guard.brightness == 0
    press("+", guard)
    assert guard.brightness == 5


def test_lamp_test_shows_each_colour_then_each_lamp_alone():
    guard = light(brightness=50)
    press("t", guard)
    seen = []
    for now in np.arange(10, 10 + 9 + LAMPS / 20 - 0.01, TICK):
        lamps = tuple(guard.at(now))
        if not seen or lamps != seen[-1]:
            seen.append(lamps)
    colours = [(127, 0, 0), (0, 127, 0), (0, 0, 127)]
    alone = [tuple(127 * (i // 3 == lamp) for i in range(LAMPS * 3)) for lamp in range(LAMPS)]
    assert seen == [colour * LAMPS for colour in colours] + alone
    press("b", guard)
    assert not any(guard.at(20))        # Blackout wins over the test too
    press("b", guard)
    press("T", guard)
    assert lamp(guard, 21) == tuple(value // 2 for value in PLAIN)


def test_lamp_test_starts_again_after_the_last_lamp():
    assert lamp_test.moment(1304, 9 + 1303 / 20 + 0.01) == (None, 1303)
    assert lamp_test.moment(1304, 9 + 1304 / 20 + 0.01) == (0, None)


# ---- from the app to Light Guard -------------------------------------------------

def read(reader, messages, now=0.0):
    return [p for m in messages if (p := reader.read(m, now)) is not None]


def test_picture_travels_in_parts():
    colours = os.urandom(1304 * 3)
    messages = list(pack(7, 1, colours))
    assert len(messages) == 4
    assert max(map(len, messages)) <= 1202
    assert read(PictureReader(1304, 2), messages) == [colours]


def test_incomplete_picture_is_never_shown():
    reader = PictureReader(1304, 2)
    first = list(pack(7, 1, bytes([1]) * 3912))
    second = list(pack(7, 2, bytes([2]) * 3912))
    assert read(reader, first[:3] + second[:2]) == []
    assert read(reader, first[3:] + second[2:]) == [bytes([2]) * 3912]


def test_wrong_messages_are_ignored():
    reader = PictureReader(LAMPS, 2)
    good = next(pack(7, 1, RED))
    for message in (b"", b"hello", b"X" + good[1:], good[:-1], good + b"\0",
                    good[:12] + b"\x05\x00" + good[14:]):
        assert reader.read(message, 0) is None
    assert reader.read(good, 0) == RED


def test_app_of_another_chandelier_is_refused():
    reader = PictureReader(LAMPS, 2)
    assert read(reader, pack(7, 1, RED * 2)) == []
    assert reader.wrong_size == LAMPS * 2


def test_second_app_is_refused_until_the_first_is_gone():
    reader = PictureReader(LAMPS, 2)
    assert read(reader, pack(1, 50, RED), 0) == [RED]
    assert read(reader, pack(2, 1, BLUE), 1) == []
    assert reader.second_app_time == 1
    assert read(reader, pack(2, 2, BLUE), 2.1) == [BLUE]


def test_app_strips_share_one_picture():
    import hardware.HardwareFactory as HardwareFactory
    infos = {"hardware_profile": "full", "luminosity": 30}
    HardwareFactory.use_light_guard(infos)
    assert infos["luminosity"] == 100       # one dimmer only
    first, second = HardwareFactory.create_hardware(infos)
    for strip in (first, second):
        strip.sock.close()
        strip.sock = MagicMock()
    first[[0, 784]] = np.array([[1, 2, 3], [4, 5, 6]])
    second[0] = (7, 8, 9)
    first.show()
    first.sock.sendto.assert_not_called()
    second.show()
    calls = second.sock.sendto.call_args_list
    assert {call.args[1] for call in calls} == {GUARD_ADDRESS}
    [picture] = read(PictureReader(1304, 2), [call.args[0] for call in calls])
    assert picture[:3] == bytes([1, 2, 3])
    assert picture[784 * 3:786 * 3] == bytes([4, 5, 6, 7, 8, 9])


def test_no_other_window_opens_with_the_app():
    """The full app and the phone page replace the old control panel."""
    import hardware.HardwareFactory as HardwareFactory
    infos = {"hardware_profile": "full"}
    HardwareFactory.use_light_guard(infos)
    with patch.dict(os.environ, {"DISPLAY": ":0"}), patch.object(HardwareFactory.subprocess, "Popen") as program:
        os.environ.pop("SDL_VIDEODRIVER", None)     # a computer with a screen
        strips = HardwareFactory.create_hardware(infos)
    for strip in strips:
        strip.sock.close()
    program.assert_not_called()


# ---- from Light Guard to the controller --------------------------------------------

def test_each_strip_starts_its_own_universe():
    addresses = artnet.patch([785, 519], 1)
    assert [a[0] for a in addresses] == list(range(1, 10))
    assert addresses[4] == (5, 680 * 3, 785 * 3)
    assert addresses[5] == (6, 785 * 3, 955 * 3)
    assert addresses[-1][2] == 1304 * 3
    with pytest.raises(ValueError):
        artnet.patch([785], 32765)


def test_fake_controller_accepts_and_shows_the_same_light():
    addresses = artnet.patch([785, 519], 1)
    controller = Controller(range(1, 10))
    with patch("light_guard.artnet.socket.socket") as socket_class:
        sender = artnet.Sender("127.0.0.2", "127.0.0.1", addresses)
        sent = socket_class.return_value.sendto
        for step in range(300):         # past 255, where the number starts again
            light = np.full(3912, step % 200, np.uint8).tobytes()[:-3] + b"\x01\x02\x03"
            sent.reset_mock()
            sender.send(light)
            for call in sent.call_args_list:
                assert controller.receive(call.args[0], "127.0.0.1", 6454,
                                          step * TICK) == "accepted"
    state = controller.state(300 * TICK)
    assert (state["refused"], state["remarks"], state["lost"]) == (0, 0, 0)
    for universe, start, end in addresses:
        shown = controller._universes[universe].shown
        assert shown[:end - start] == light[start:end]
        assert not any(shown[end - start:])


def test_pulled_cable_does_not_stop_the_sender():
    with patch("light_guard.artnet.socket.socket") as socket_class:
        sender = artnet.Sender("127.0.0.2", "127.0.0.1", artnet.patch([10], 1))
        socket_class.return_value.sendto.side_effect = OSError("unreachable")
        sender.send(bytes(30))
        assert "unreachable" in sender.problem
        socket_class.return_value.sendto.side_effect = None
        sender.send(bytes(30))
        assert sender.problem is None


def test_colour_order_and_white():
    lamps = bytes([10, 20, 30, 200, 100, 0])
    assert Wiring([2], 1, "GRB").to_controller(lamps) == bytes([20, 10, 30, 100, 200, 0])
    assert Wiring([2], 1, "RGBW").to_controller(lamps) == bytes([0, 10, 20, 10,
                                                                200, 100, 0, 0])
    assert Wiring([2], 1, "WGRB").to_controller(lamps)[:4] == bytes([10, 10, 0, 20])


def test_white_lamps_fit_128_in_a_universe():
    wiring = Wiring([200, 10], 5, "GRBW")
    assert wiring.addresses == [(5, 0, 512), (6, 512, 800), (7, 800, 840)]


def test_only_the_connected_lamps_are_sent():
    picture = np.arange(30, dtype=np.uint8).tobytes()       # 6 lamps, then 4
    wiring = Wiring([6, 4], 1, connected=[2, 1])
    assert wiring.lamps == 3
    assert wiring.connected(picture).tolist() == [0, 1, 2, 3, 4, 5, 18, 19, 20]
    assert wiring.addresses == [(1, 0, 6), (2, 6, 9)]
    spare_strip = Wiring([785, 519], 1, "GRB", connected=[180])
    assert spare_strip.addresses == [(1, 0, 510), (2, 510, 540)]
    for wrong in ([7], [1, 1, 1], [0, 0]):
        with pytest.raises(ValueError):
            Wiring([6, 4], 1, connected=wrong)


def test_artsync_comes_after_the_whole_picture():
    wiring = Wiring([785, 519], 1)
    controller = Controller(range(1, 10))
    with patch("light_guard.artnet.socket.socket") as socket_class:
        sender = artnet.Sender("127.0.0.2", "127.0.0.1", wiring.addresses, "192.168.1.255")
        sent = socket_class.return_value.sendto
        for step in range(5):
            sent.reset_mock()
            sender.send(bytes([step + 1]) * 3912)
            assert [call.args[1][0] for call in sent.call_args_list] == (
                ["127.0.0.2"] * 9 + ["192.168.1.255"])
            for call in sent.call_args_list:
                assert controller.receive(call.args[0], "127.0.0.1", 6454, step * TICK,
                                          call.args[1][0].endswith("255")) == "accepted"
            assert controller._universes[9].shown[0] == step + 1
    state = controller.state(5 * TICK)
    assert state["pictures"] == 5
    assert (state["remarks"], state["torn"], state["sync"]) == (0, 0, True)


# ---- settings ------------------------------------------------------------------------

def test_shipped_settings_are_safe():
    settings = read_settings()
    assert settings.controller_ip == "127.0.0.2"    # the fake controller
    assert settings.brightness_limit <= 30          # until the flash limit exists
    assert strip_sizes("full") == [785, 519]
    assert strip_sizes("small") == [249]


@pytest.mark.parametrize("change", [
    {"brightness_limit": 101}, {"brightness": "30"}, {"brightness": True},
    {"plain_light": [1, 2]}, {"plain_light": [0, 0, 256]}, {"first_universe": -1},
    {"controller_ip": "lamps"}, {"send_from": ""}, {"brigthness": 3},
    {"connected_lamps": 180}, {"connected_lamps": [-1]}, {"colour_order": "RGG"},
    {"colour_order": "WW"}, {"sync_to": "everybody"},
])
def test_wrong_settings_are_refused(tmp_path, change):
    file = tmp_path / "settings.json"
    file.write_text(json.dumps({**json.loads(FILE.read_text(encoding="utf-8")), **change}))
    with pytest.raises(WrongSettings):
        read_settings(file)


def test_light_guard_never_imports_the_app():
    allowed = {"light_guard", "config", "config.chandeliers", "numpy"}
    for file in (ROOT / "light_guard").glob("*.py"):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module] if isinstance(node, ast.ImportFrom) else [])
            for name in names:
                assert (name in allowed or name.startswith("light_guard.")
                        or name.split(".")[0] in sys.stdlib_module_names), f"{file.name}: {name}"
