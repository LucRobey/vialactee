"""The app comes back by itself, with the same show and without the effect that was stuck.

Small programs stand for the app here. The agreed test, with the real app, is
tools/restart_trial.py.
"""
import sys
import time
from types import SimpleNamespace

import numpy as np
import pytest

import core.ByHand as ByHand
import core.EffectGuard as EffectGuard
import core.PanelCommands as PanelCommands
from core.Mode_master import Mode_master
from core.ShowKeeper import ShowKeeper
from light_guard import app_keeper, show_memory
from light_guard.app_keeper import AppKeeper
from light_guard.keys_memory import KeysMemory
from light_guard.light import Light
from music.api import Listener

SLEEPS = "import time; time.sleep(30)"


def wait_until(true, seconds=5):
    end = time.perf_counter() + seconds
    while not true() and time.perf_counter() < end:
        time.sleep(0.01)
    assert true()


@pytest.fixture
def keep(tmp_path, monkeypatch):
    """Starts a keeper around a small program. `pictures` is what it "sends"."""
    monkeypatch.setattr(app_keeper, "LOOK_EVERY_S", 0.01)
    monkeypatch.setattr(app_keeper, "STUCK_S", 0.2)
    keepers = []

    def start(program):
        starts = []

        class Counted(app_keeper.ProcessTree):
            def __init__(self, *arguments):
                starts.append(time.perf_counter())
                super().__init__(*arguments)

        monkeypatch.setattr(app_keeper, "ProcessTree", Counted)
        pictures = SimpleNamespace(last=None)
        keeper = AppKeeper([sys.executable, "-c", program], tmp_path, tmp_path,
                           lambda: pictures.last, lambda: None)
        keepers.append(keeper)
        keeper.start()
        return keeper, starts, pictures

    yield start
    for keeper in keepers:
        keeper.stop()


# ---- Light Guard's side --------------------------------------------------------------

def test_third_stop_close_together_gives_up_until_the_restart_key(keep):
    keeper, starts, _ = keep("raise SystemExit(1)")
    wait_until(lambda: keeper.gave_up)
    assert len(starts) == 3
    time.sleep(0.1)
    assert len(starts) == 3
    assert "press R" in keeper.status()[-1]
    keeper.restart()
    wait_until(lambda: len(starts) == 6)


def test_old_stops_are_forgotten(keep, monkeypatch):
    monkeypatch.setattr(app_keeper, "WINDOW_S", 0.0)
    keeper, starts, _ = keep("raise SystemExit(1)")
    wait_until(lambda: len(starts) > 5)
    assert not keeper.gave_up


def test_a_restart_asked_by_the_app_does_not_count(keep):
    keeper, starts, _ = keep(f"raise SystemExit({show_memory.RESTART_CODE})")
    wait_until(lambda: len(starts) > 4)
    assert not keeper.gave_up


def test_stuck_effect_is_named_and_left_out(keep, tmp_path):
    running = show_memory.RunningEffect(tmp_path)
    running.set("Power Bar")
    keeper, starts, pictures = keep(SLEEPS)
    wait_until(lambda: starts)
    time.sleep(0.3)
    assert len(starts) == 1             # a slow start is not a stuck app
    pictures.last = time.perf_counter()
    wait_until(lambda: len(starts) == 2)
    assert show_memory.left_out(tmp_path) == ["Power Bar"]
    assert "Power Bar" in keeper.note
    running.close()


def test_stuck_outside_an_effect_leaves_nothing_out(keep, tmp_path):
    _, starts, pictures = keep(SLEEPS)
    wait_until(lambda: starts)
    pictures.last = time.perf_counter()
    wait_until(lambda: len(starts) == 2)
    assert show_memory.left_out(tmp_path) == []


def test_what_the_app_started_is_stopped_too(keep, tmp_path):
    # The child writes the time again and again, and outlives the app that started it.
    child = ("import time, pathlib\nwhile True:\n"
             " pathlib.Path('alive').write_text(str(time.time())); time.sleep(0.02)")
    program = ("import subprocess, sys, time, os\n"
               "if os.path.exists('second'): time.sleep(30)\n"
               "open('second', 'w').close()\n"
               f"subprocess.Popen([sys.executable, '-c', {child!r}])\n"
               "while not os.path.exists('alive'): time.sleep(0.01)\n")
    _, starts, _ = keep(program)
    wait_until(lambda: len(starts) == 2)
    alive = tmp_path / "alive"
    time.sleep(0.1)
    before = alive.read_text()
    time.sleep(0.2)
    assert alive.read_text() == before


def test_keys_come_back_only_in_the_same_show(tmp_path, monkeypatch):
    def new_light():
        return Light(1, [1, 1, 1], 30, 30)

    light = new_light()
    memory = KeysMemory(tmp_path, light)
    assert not memory.came_back
    light.blackout = True
    light.set_brightness(10)
    memory.save(0)
    show_memory.leave_out(tmp_path, "Power Bar")

    light = new_light()
    assert KeysMemory(tmp_path, light).came_back
    assert (light.blackout, light.plain_pressed, light.brightness) == (True, False, 10)

    monkeypatch.setattr(show_memory, "age", lambda path: 301)
    light = new_light()
    assert not KeysMemory(tmp_path, light).came_back
    assert (light.blackout, light.plain_pressed, light.brightness) == (False, False, 10)      # the Master stays
    assert show_memory.left_out(tmp_path) == []
    memory = KeysMemory(tmp_path, light)
    light.set_brightness(0)
    memory.save(0)
    light = new_light()
    KeysMemory(tmp_path, light)
    assert light.brightness == 30       # never a dark start


@pytest.mark.parametrize("content", ["", "{", "[]", '{"left_out": 3}'])
def test_a_broken_file_is_an_empty_memory(tmp_path, content):
    show_memory.show_file(tmp_path).write_text(content)
    assert show_memory.left_out(tmp_path) == []


# ---- the app's side ------------------------------------------------------------------

def new_app(folder):
    infos = {"hardware_profile": "full", "HARDWARE_MODE": "none", "printCpuFpsInfo": False}
    mode_master = Mode_master(Listener(infos), infos, np.zeros((785, 3), np.uint8),
                              np.zeros((519, 3), np.uint8))
    keeper = ShowKeeper(str(folder), mode_master)
    return mode_master, keeper


def saved_then_started_again(folder, keeper):
    assert show_memory.write(show_memory.show_file(folder), keeper._show())
    return new_app(folder)


def effects(mode_master):
    return {segment.id: segment.activ_mode for segment in mode_master.segments_list}


def test_same_place_effects_and_hold_come_back(tmp_path):
    app, keeper = new_app(tmp_path)
    assert not keeper.restored
    assert PanelCommands.start_storage_place(app, "Metronome Pillars") == ""
    for number, segment in enumerate(app.segments_list):
        allowed = ("Rainbow", "Middle Bar", "Shining Stars")
        segment.force_mode("Metronome" if segment.id.startswith("v") else allowed[number % 3])
    app.transitions.set_locked(True)
    again, keeper = saved_then_started_again(tmp_path, keeper)
    assert keeper.restored
    assert effects(again) == effects(app)
    assert again._storage_place == "Metronome Pillars"
    status = again.transitions.get_status()
    assert status.is_locked and not status.is_pending


def test_the_first_sound_heard_does_not_change_the_show_that_came_back(tmp_path):
    _, keeper = new_app(tmp_path)
    again, _ = saved_then_started_again(tmp_path, keeper)
    director = again.transitions._director
    new_song = SimpleNamespace(is_song_change=True, live_is_song_change=True,
                               live_is_verse_chorus_change=True, is_drop_impact=True)
    nothing = SimpleNamespace()
    assert not any(director.update(0.1, new_song) for _ in range(99))
    assert not any(director.update(0.1, nothing) for _ in range(60))
    assert director.update(0.1, SimpleNamespace(is_song_change=True))


def test_a_person_can_change_the_show_that_came_back(tmp_path):
    _, keeper = new_app(tmp_path)
    again, _ = saved_then_started_again(tmp_path, keeper)
    again.transitions.request_next()
    assert again.transitions.get_status().is_pending


def test_room_effect_picked_by_hand_comes_back(tmp_path):
    app, keeper = new_app(tmp_path)
    assert app.handle_panel_command({"type": "set_global_mode", "mode": "Mosaic"})
    again, _ = saved_then_started_again(tmp_path, keeper)
    assert set(effects(again).values()) == {"Mosaic"}
    assert again._storage_place == "" and again._use_global_modes


def test_stuck_effect_does_not_come_back(tmp_path):
    app, keeper = new_app(tmp_path)
    for segment in app.segments_list:
        segment.force_mode("Rainbow")
    show_memory.write(show_memory.show_file(tmp_path), keeper._show())
    show_memory.leave_out(tmp_path, "Rainbow")
    again, keeper = new_app(tmp_path)
    playing = set(effects(again).values())
    assert "Rainbow" not in playing and EffectGuard.SAFE_LIGHT not in playing
    assert "Rainbow" in again.broken_effects
    assert keeper._show()["left_out"] == ["Rainbow"]


def test_light_guard_can_read_which_effect_is_drawing(tmp_path):
    app, _ = new_app(tmp_path)
    segment = app.segments_list[0]
    mode = segment.modes[segment.activ_mode]
    seen = []
    mode.update = lambda: seen.append(show_memory.running_effect(tmp_path))
    segment._draw(mode, segment.rgb_list)
    assert seen == [segment.activ_mode]
    assert show_memory.running_effect(tmp_path) == ""


def test_a_strange_file_does_not_stop_the_app(tmp_path):
    show_memory.write(show_memory.show_file(tmp_path),
                      {"effects": {"v1": ["?"]}, "place": 12, "left_out": ["No Such Effect"]})
    app, _ = new_app(tmp_path)
    assert len(effects(app)) == len(app.segments_list)


def test_after_a_night_only_the_scene_comes_back(tmp_path):
    app, keeper = new_app(tmp_path)
    assert PanelCommands.start_storage_place(app, "Metronome Pillars") == ""
    app.transitions.set_locked(True)
    assert show_memory.write(show_memory.show_file(tmp_path), {**keeper._show(), "left_out": ["Rainbow"]})
    show_memory.new_evening(tmp_path)
    again, keeper = new_app(tmp_path)
    assert keeper.restored and again._storage_place == "Metronome Pillars"
    assert not again.transitions.get_status().is_locked and "Rainbow" not in again.broken_effects
    ByHand.take(again)                  # by hand at the end of the night: the scene of before
    assert again._storage_place == ""
    assert show_memory.write(show_memory.show_file(tmp_path), keeper._show())
    show_memory.new_evening(tmp_path)
    assert new_app(tmp_path)[0]._storage_place == "Metronome Pillars"


def test_each_chandelier_keeps_its_own_show(tmp_path, monkeypatch):
    app, keeper = new_app(tmp_path)
    assert PanelCommands.start_storage_place(app, "Metronome Pillars") == ""
    put_back = []       # the scene draws its effects by chance: look at what is taken from the file
    monkeypatch.setattr(ShowKeeper, "_put_effects_back", lambda self, deck, saved: put_back.append(saved) or True)
    show = {**keeper._show(), "chandelier": "other", "scenes": {"other": "place:Metronome Pillars"}}
    assert show_memory.write(show_memory.show_file(tmp_path), show)
    again, keeper = new_app(tmp_path)       # never opened before: the scene of the same name, with its own effects
    assert again._storage_place == "Metronome Pillars" and not put_back
    show["scenes"]["full"] = "place:Test Day"
    assert show_memory.write(show_memory.show_file(tmp_path), show)
    again, keeper = new_app(tmp_path)
    assert again._storage_place == "Test Day" and not put_back
    assert keeper._show()["scenes"] == {"other": "place:Metronome Pillars", "full": "place:Test Day"}
