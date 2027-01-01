"""The simple page (light_guard/page.py): its PIN, its buttons, and what it says is true.

The page itself is tried on a phone-sized screen by hand; these tests are the server side.
"""
import asyncio
import http.client
import json
import socket
import threading
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import connectors.Light_Guard_Link as Light_Guard_Link
from light_guard import answers, app_link
from light_guard.__main__ import press
from light_guard.answers import ControllerAnswers
from light_guard.app_link import AppLink
from light_guard.light import Light
from light_guard.page import Desk, band, page_server
from light_guard.pin import WAIT_S, WRONG_PINS_ALLOWED, Pin
from music.TapTempo import TapTempo


class App:
    """The app, as the page sees it."""

    def __init__(self):
        self.asked = []
        self.result = {"applied": True}
        self.now = {"place": "Free", "places": ["Free"], "sound": True, "tap": None}

    def state(self):
        return self.now

    def ask(self, action, **payload):
        self.asked.append((action, payload))
        return self.result


@pytest.fixture
def page(tmp_path):
    light = Light(4, [100, 60, 20], 20, 30)
    guard = SimpleNamespace(sent=bytes(12), lamps_answer=lambda now: True)
    app = App()
    pin = Pin(tmp_path / "pin.json")
    desk = Desk(guard, light, app)
    server = page_server(desk, pin, 0, "127.0.0.1")
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()

    def call(path, body=None, cookie=None, kind="application/json"):
        phone = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        headers = {"Cookie": cookie} if cookie else {}
        if body is None:
            phone.request("GET", path, headers=headers)
        else:
            text = body if isinstance(body, str) else json.dumps(body)
            phone.request("POST", path, text, {**headers, "Content-Type": kind})
        answer = phone.getresponse()
        content = answer.read()
        phone.close()
        return answer, content

    def enter():
        answer, _ = call("/pin", {"pin": pin.pin})
        return answer.getheader("Set-Cookie").split(";")[0]

    yield SimpleNamespace(light=light, app=app, desk=desk, pin=pin, call=call, enter=enter)
    server.shutdown()
    server.server_close()


def do(page, wish, cookie=None):
    answer, content = page.call("/do", wish, cookie or page.enter())
    assert answer.status == 200
    return json.loads(content)


# ---- the PIN -----------------------------------------------------------------------

def test_nothing_without_the_pin(page):
    assert page.call("/")[0].status == 200      # only the door, with nothing private
    assert page.pin.pin.encode() not in page.call("/")[1]
    for cookie in (None, "light_guard_pass=", "light_guard_pass=wrong", "light_guard_pass=é;"):
        assert page.call("/state", cookie=cookie and cookie.encode("latin-1"))[0].status == 401
        assert page.call("/do", {"blackout": True}, cookie and cookie.encode("latin-1"))[0].status == 401
    assert page.light.blackout is False


def test_the_pin_opens_and_the_phone_is_remembered_after_a_restart(page, tmp_path):
    cookie = page.enter()
    assert page.call("/state", cookie=cookie)[0].status == 200
    again = Pin(tmp_path / "pin.json")
    assert again.pin == page.pin.pin and again.is_pass(cookie.split("=")[1])
    assert not Pin(tmp_path / "other.json").is_pass(cookie.split("=")[1])


def test_guessing_the_pin_is_slowed_but_known_phones_are_not(page):
    cookie = page.enter()
    for _ in range(WRONG_PINS_ALLOWED):
        answer, content = page.call("/pin", {"pin": "wrong"})
        assert answer.status == 403
    assert json.loads(content)["wait"] == WAIT_S
    assert page.call("/pin", {"pin": page.pin.pin})[0].status == 403    # even the right one
    assert do(page, {"blackout": True}, cookie)["why_not"] == ""
    with patch("light_guard.pin.time.perf_counter", return_value=time.perf_counter() + WAIT_S + 1):
        assert page.pin.enter(page.pin.pin)[0]


@pytest.mark.parametrize("text", ["", "{", '{"pin": "1", "secret": "x"}', "[]", '{"pin": 1234}'])
def test_a_broken_pin_file_gives_a_new_pin(tmp_path, text):
    file = tmp_path / "pin.json"
    file.write_text(text)
    made = Pin(file)
    assert len(made.pin) == 4 and Pin(file).pin == made.pin


def test_strange_requests_do_nothing(page):
    cookie = page.enter()
    for body in ("{", "", "[" * 1900, "x" * 3000):
        assert page.call("/do", body, cookie)[0].status == 400
    assert page.call("/do", {"blackout": True}, cookie, kind="text/plain")[0].status == 400
    for wish in ([], {}, {"blackout": 1}, {"blackout": None}, {"master": True}, {"master": "9"},
                 {"plain": True, "blackout": True}, {"limit": 100}, {"place": 3}):
        assert do(page, wish, cookie)["why_not"] == "Not understood."
    assert (page.light.blackout, page.light.plain_pressed, page.light.brightness) == (False, False, 20)
    assert page.app.asked == []


# ---- the buttons ---------------------------------------------------------------------

def test_blackout_plain_and_master_need_no_app(page):
    page.app.now = page.app.result = None
    for _ in range(2):          # twice the same wish is not "on, then off"
        assert do(page, {"blackout": True})["state"]["blackout"] is True
    assert not any(page.light.at(0))
    assert do(page, {"blackout": False})["state"]["blackout"] is False
    assert do(page, {"plain": True})["state"]["plain"] is True
    assert do(page, {"master": 100})["state"]["master"] == 30      # its limit
    assert do(page, {"master": -5})["state"]["master"] == 0
    assert do(page, {"place": "Free"})["why_not"] == "The app does not answer."


def test_plain_light_ends_blackout(page):
    do(page, {"blackout": True})
    state = do(page, {"plain": True})["state"]
    assert (state["plain"], state["blackout"]) == (True, False) and any(page.light.at(0))
    do(page, {"blackout": True})
    assert do(page, {"plain": False})["state"]["blackout"] is True
    page.light.plain_pressed = True
    press("p", page.light)              # the key of the window: from Blackout, always plain light
    assert (page.light.plain_pressed, page.light.blackout) == (True, False)


def test_an_app_that_stopped_too_often_is_started_again_from_the_page(page):
    asked = []
    page.desk._keeper = keeper = SimpleNamespace(gave_up=False, restart=lambda: asked.append(1))
    assert do(page, {"restart": True})["state"]["gave_up"] is False and not asked       # it runs: leave it alone
    keeper.gave_up = True
    assert do(page, {"restart": True})["state"]["gave_up"] is True and asked == [1]


def test_choosing_a_place_ends_plain_light_but_not_blackout(page):
    page.light.blackout = page.light.plain_pressed = True
    state = do(page, {"place": "Four Effects"})["state"]
    assert page.app.asked == [("start_storage_place", {"name": "Four Effects"})]
    assert (state["plain"], state["blackout"]) == (False, True)


def test_a_place_that_cannot_play_changes_nothing_and_says_why(page):
    page.light.plain_pressed = True
    page.app.result = {"applied": False, "message": "No effect is called 'X'"}
    answer = do(page, {"place": "Broken"})
    assert answer["why_not"] == "No effect is called 'X'" and answer["state"]["plain"] is True


def test_tap_gives_the_moment_of_the_press(page):
    do(page, {"tap": 1234.5})
    do(page, {"auto": True})
    assert page.app.asked == [("tap_beat", {"at": 1234.5}), ("auto_beat", {})]


def test_band_is_what_is_sent():
    assert band(b"", 30) == []
    assert set(band(bytes(3912), 30)) == {"#000000"}
    assert set(band(bytes([76, 0, 0]) * 1304, 30)) == {"#fd0000"}


# ---- "lamps answering" ------------------------------------------------------------------

def test_lamps_answering_and_said_in_time_when_the_cable_is_out():
    sock = MagicMock()
    messages = []

    def read(_):
        if not messages:
            raise BlockingIOError
        return messages.pop()

    sock.recvfrom.side_effect = read
    lamps = ControllerAnswers(sock, ("10.0.0.5", 6454))
    assert lamps.answering(0) is None
    lamps.step(0)
    assert lamps.answering(5) is None                   # too early to know
    assert lamps.answering(8) is False                  # never answered
    good = answers.ANSWER_START + bytes(200)
    messages.append((good, ("10.0.0.9", 6454)))         # someone else
    messages.append((b"Art-Net\x00\x00\x50", ("10.0.0.5", 6454)))
    lamps.step(8)
    assert lamps.answering(8) is False
    messages.append((good, ("10.0.0.5", 6454)))
    lamps.step(9)
    assert lamps.answering(9) is True
    sock.sendto.side_effect = OSError("no cable")
    said = next(t for t in range(9, 40) if not (lamps.step(t) or lamps.answering(t)))
    assert said - 9 <= 9        # the page asks twice per second: 10 s in all


def test_the_fake_controller_accepts_the_question():
    import sys
    from pathlib import Path
    folder = str(Path(__file__).resolve().parents[1] / "tools" / "fake_controller")
    sys.path.insert(0, folder)
    try:
        from controller import Controller
    finally:
        sys.path.remove(folder)
    controller = Controller([1, 2])
    assert controller.receive(answers.QUESTION, "127.0.0.1", 6454, 0) == "accepted"
    assert controller.state(0)["remarks"] == 0


# ---- the link with the app -----------------------------------------------------------------

def make_link(**listener):
    master = MagicMock(_storage_place="Free", _storage_places={"Free": 1, "Four Effects": 2})
    master.process_instruction = AsyncMock(return_value={"applied": True})
    master.listener = SimpleNamespace(tap_status=lambda: None, last_audio_callback_time=None,
                                      signals=SimpleNamespace(loudness=0.0), **listener)
    return Light_Guard_Link.LightGuardLink(master)


def test_question_and_answer_between_the_two_programs():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        address = probe.getsockname()
    link, app = make_link(), AppLink(address)

    async def play():
        with patch.object(Light_Guard_Link, "ADDRESS", address):
            task = asyncio.create_task(link.run())
            await asyncio.sleep(0.05)
            result = await asyncio.to_thread(app.ask, "start_storage_place", name="Four Effects")
            refused = await asyncio.to_thread(app.ask, "set_luminosity", value=100)
            # A stuck show: no answer, and the wish is not done later.
            slow = asyncio.get_running_loop().run_in_executor(None, lambda: app.ask("tap_beat"))
            time.sleep(1.3)
            nothing = await slow
            await asyncio.sleep(0.05)
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        return result, refused, nothing

    result, refused, nothing = asyncio.run(play())
    assert result == {"applied": True} and refused["applied"] is False and nothing is None
    assert app.state()["places"] == ["Free", "Four Effects"]
    link.mode_master.process_instruction.assert_awaited_once_with(
        {"page": "live_deck", "action": "start_storage_place", "payload": {"name": "Four Effects"}})
    with patch.object(app_link.time, "perf_counter", return_value=time.perf_counter() + 4):
        assert app.state() is None      # old news is not shown as true


def test_the_engine_knows_when_the_show_is_hidden():
    """The clock of a Cue List waits during Blackout and Plain light."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        address = probe.getsockname()
    link, hidden = make_link(), [False]
    app = AppLink(address, held=lambda: hidden[0])

    async def play():
        with patch.object(Light_Guard_Link, "ADDRESS", address):
            task = asyncio.create_task(link.run())
            await asyncio.sleep(0.05)
            for hidden[0] in (False, True, False):
                await asyncio.to_thread(app.ask)
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    asyncio.run(play())
    assert [call.args for call in link.mode_master.cues.hold.call_args_list] == [(False,), (True,), (False,)]


def test_an_old_question_is_never_done():
    link = make_link()
    assert asyncio.run(link.answer_in_time(time.time() - 1.1, "tap_beat", {})) is None
    link.mode_master.process_instruction.assert_not_awaited()
    assert asyncio.run(link.answer_in_time(time.time(), "tap_beat", {}))["result"] == {"applied": True}


def test_sound_heard():
    link = make_link()
    listener = link.mode_master.listener
    assert link.sound_heard(100) is False               # nothing ever arrived
    listener.last_audio_callback_time = 100
    assert link.sound_heard(100) is False               # samples, all silent
    listener.signals.loudness = 0.4
    assert link.sound_heard(100) is True
    listener.signals.loudness, listener.last_audio_callback_time = 0.0, 102
    assert link.sound_heard(102) is True                # a short stop in the music
    listener.last_audio_callback_time = 104
    assert link.sound_heard(104) is False
    listener.signals.loudness = 0.4                     # the sound card is stuck
    assert link.sound_heard(107) is False
    listener.sound_heard = True                         # the Listener's own rule wins
    assert link.sound_heard(107) is True


def test_tap_status_is_the_same_as_after_a_press():
    tap = TapTempo()
    assert tap.status() == {"taps": 0, "active": False, "bpm": None}
    for i in range(4):
        tap.press(100 + i * 0.5)
    assert tap.status() == {"taps": 4, "active": True, "bpm": 120.0}
