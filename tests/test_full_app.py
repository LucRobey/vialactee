"""The full app: what Light Guard serves (light_guard/full_app.py), the door into the engine
(connectors/App_Door.py) and the saved setup (core/SetupStore.py)."""
import asyncio
import http.client
import json
import re
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest
from aiohttp.test_utils import TestClient, TestServer

from connectors.App_Door import AppDoor, what_plays
from core.SetupStore import SetupError, SetupStore
from light_guard.full_app import FOLDER, FullApp, page_file, strip_places
from light_guard.light import Light
from light_guard.page import Desk, page_server
from light_guard.pin import Pin
from light_guard.settings import strip_sizes
from light_guard.wiring import Wiring
from tests.test_storage_places import make_mode_master


# ---- what Light Guard serves -------------------------------------------------------------

class Engine:
    """Stands in for the engine behind Light Guard."""

    def __init__(self):
        self.asked = []

    def ask_engine(self, method, path, body=None):
        self.asked.append((method, path, body))
        return 200, b'{"fine": true}'


@pytest.fixture
def page(tmp_path):
    light = Light(2, [1, 2, 3], 20, 30)
    guard = SimpleNamespace(sent=bytes(6), lamps_answer=lambda now: True, whole_picture=lambda: b"abcdef")
    app = FullApp(guard, [{"id": "a"}])
    engine = Engine()
    app.ask_engine = engine.ask_engine
    pin = Pin(tmp_path / "pin.json")
    server = page_server(Desk(guard, light, MagicMock()), pin, 0, "127.0.0.1", full_app=app)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()

    def call(path, body=None, opened=True, kind="application/json"):
        line = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        headers = {"Cookie": f"light_guard_pass={pin.enter(pin.pin)[0]}"} if opened else {}
        line.request("GET" if body is None else "POST", path, body, {**headers, "Content-Type": kind})
        answer = line.getresponse()
        content = answer.read()
        line.close()
        return answer.status, content

    yield SimpleNamespace(call=call, engine=engine)
    server.shutdown()
    server.server_close()


def test_only_the_files_are_open_without_the_pin(page):
    assert page.call("/app/", opened=False)[0] == page.call("/app/main.js", opened=False)[0] == 200
    for path in ("/app/strips", "/app/picture", "/app/engine/state"):
        assert page.call(path, opened=False)[0] == 401
    assert page.call("/app/engine/do", b"{}", opened=False)[0] == 401
    assert page.engine.asked == []


def test_the_light_and_the_engine_with_the_pin(page):
    assert page.call("/app/picture") == (200, b"abcdef")
    assert json.loads(page.call("/app/strips")[1]) == [{"id": "a"}]
    big = json.dumps({"action": "save", "payload": {"text": "x" * 500_000}}).encode()
    assert page.call("/app/engine/do", big)[0] == page.call("/app/engine/state")[0] == 200
    assert page.engine.asked == [("POST", "/do", big), ("GET", "/state", None)]
    assert page.call("/app/engine/do", b"{}", kind="text/plain")[0] == 400     # from another web site


def test_nothing_outside_the_folder_is_served(page):
    for path in ("../config/page_pin.json", "../light_guard/page.html", "../app.css", "nothing.html", "pages", "/etc/passwd"):
        assert page_file(path) is None
        assert page.call("/app/" + path)[0] == 404


def test_every_file_that_the_pages_name_exists():
    for file in FOLDER.rglob("*"):
        if file.suffix not in (".html", ".css", ".js"):
            continue
        text = file.read_text(encoding="utf-8")
        named = re.findall(r"""(?:src|href)="([\w./-]+)"|url\(([\w./-]+)\)|from '(\.[\w./-]+)'""", text)
        for name in filter(None, (part for found in named for part in found)):
            if name != "/patch":
                assert (file.parent / name).is_file(), f"{file.name} names {name}"
        text = text.replace("'http://www.w3.org/2000/svg'", "")      # the name of the SVG format: nothing is fetched
        assert "http://" not in text and "https://" not in text, f"{file.name}: a venue may have no internet"


def test_an_engine_that_is_not_there_is_told():
    code, body = FullApp(None, [], engine=("127.0.0.1", 1)).ask_engine("GET", "/state")
    assert code == 503 and json.loads(body)["applied"] is False


@pytest.mark.parametrize("profile", ["full", "small"])
def test_the_strips_are_in_the_order_of_the_picture(profile):
    places, sizes = strip_places(profile), strip_sizes(profile)
    assert [p["output"] for p in places] == sorted(p["output"] for p in places)
    for output, size in enumerate(sizes, 1):
        assert sum(p["lamps"] for p in places if p["output"] == output) == size


def test_a_lamp_that_is_not_connected_is_black_in_the_preview():
    wiring = Wiring([3, 3], [1, 2], connected=[2, 1])
    whole = np.arange(1, 19, dtype=np.uint8).tobytes()
    seen = np.frombuffer(wiring.whole(wiring.connected(whole)), np.uint8).reshape(-1, 3)
    assert seen[:, 0].tolist() == [1, 4, 0, 10, 0, 0]


# ---- the door into the engine --------------------------------------------------------------

def ask(mode_master, method, path, text=None, sent=0.0, header=True):
    async def go():
        async with TestClient(TestServer(AppDoor(mode_master).application())) as client:
            headers = {"X-Sent": str(time.time() + sent)} if header else {}
            answer = await client.request(method, path, data=text, headers=headers)
            return answer.status, await answer.json()
    return asyncio.run(go())


@pytest.fixture
def mode_master():
    mm = make_mode_master()
    mm.listener.bpm = 120.04
    mm.listener.sound_heard = True
    mm.listener.tap_status.return_value = None
    return mm


def test_the_state_says_what_plays(mode_master):
    code, state = ask(mode_master, "GET", "/state")
    assert code == 200 and state["place"] == "Free" and state["bpm"] == 120.0
    assert sorted(s for p in state["playing"] for s in p["strips"]) == sorted(s.id for s in mode_master.segments_list)


def test_during_a_change_the_effect_that_comes_in_is_told():
    a = SimpleNamespace(id="a", activ_mode="Rainbow", is_in_transition=True, target_mode_name="Mosaic")
    b = SimpleNamespace(id="b", activ_mode="Mosaic", is_in_transition=False, target_mode_name=None)
    assert what_plays([a, b]) == [{"effect": "Mosaic", "strips": ["a", "b"]}]


def test_new_look_and_an_unknown_action(mode_master):
    code, answer = ask(mode_master, "POST", "/do", '{"action": "new_look"}')
    assert code == 200 and answer["result"]["applied"] and mode_master.transitions._director.is_pending
    mode_master.transitions.set_locked(True)
    assert not ask(mode_master, "POST", "/do", '{"action": "new_look"}')[1]["result"]["applied"]
    assert not ask(mode_master, "POST", "/do", '{"action": "restart_raspberry_pi"}')[1]["result"]["applied"]


def test_the_light_of_both_decks(mode_master):
    async def go():
        async with TestClient(TestServer(AppDoor(mode_master).application())) as client:
            answer = await client.get("/pictures", headers={"X-Sent": str(time.time())})
            return answer.status, await answer.read()
    code, light = asyncio.run(go())
    assert code == 200 and light == mode_master.decks.pictures()
    assert len(light) == 2 * 3 * sum(strip_sizes("full"))


def test_old_foreign_and_strange_questions_do_nothing(mode_master):
    wish = '{"action": "new_look"}'
    assert ask(mode_master, "POST", "/do", wish, sent=-5)[0] == 408
    assert ask(mode_master, "POST", "/do", wish, header=False)[0] == 403
    for strange in ("", "[]", "{", '{"action": ["new_look"]}'):
        assert ask(mode_master, "POST", "/do", strange)[0] == 400
    assert not mode_master.transitions._director.is_pending


# ---- the saved setup --------------------------------------------------------------------------

def test_a_setup_comes_back_after_a_restart(tmp_path):
    store = SetupStore("full", tmp_path)
    assert store.get("scenes", []) == [] and store.revision == 0
    store.save("scenes", [{"name": "Été"}])
    store.save("zones", {"top": ["a"]})
    again = SetupStore("full", tmp_path)
    assert (again.get("scenes"), again.get("zones"), again.revision) == ([{"name": "Été"}], {"top": ["a"]}, 2)
    again.get("scenes").append("not saved")
    assert len(again.get("scenes")) == 1
    assert SetupStore("small", tmp_path).get("scenes") is None      # one setup for each chandelier


def test_two_screens_never_overwrite_each_other(tmp_path):
    store = SetupStore("full", tmp_path)
    seen = store.revision
    store.save("scenes", ["first"], made_from=seen)
    with pytest.raises(SetupError):
        store.save("scenes", ["second"], made_from=seen)
    assert store.get("scenes") == ["first"]


@pytest.mark.parametrize("broken", ["", "{", "[]", '{"format": 99, "revision": 1, "sections": {}}'])
def test_a_broken_file_gives_the_version_before_and_is_kept(tmp_path, broken):
    store = SetupStore("full", tmp_path)
    store.save("scenes", ["one"])
    store.save("scenes", ["two"])
    (tmp_path / "full.json").write_text(broken)
    assert SetupStore("full", tmp_path).get("scenes") == ["one"]
    assert [f.read_text() for f in Path(tmp_path).glob("*unreadable*")] == [broken]


def test_a_disk_that_refuses_changes_nothing(tmp_path, monkeypatch):
    store = SetupStore("full", tmp_path)
    store.save("scenes", ["one"])
    monkeypatch.setattr("core.SetupStore.show_memory.write", lambda path, values: False)
    with pytest.raises(SetupError):
        store.save("scenes", ["two"])
    assert store.get("scenes") == ["one"] and store.revision == 1
