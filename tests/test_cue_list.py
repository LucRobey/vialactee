"""tests/test_cue_list.py - Cue Lists (core/CueList.py) on the real Mode_master and decks."""
import asyncio
from unittest import mock

import pytest

import core.DeskCommands  # noqa: F401  registers the actions
from core import CueList as module
from core.CueList import parse_list
from core.SetupStore import SetupError, SetupStore
from core.ShowKeeper import ShowKeeper
from light_guard import show_memory
from tests.test_storage_places import make_mode_master

DT = 0.1
SCENES = ("Free", "Test Day", "Test Day Room")


def build(folder):
    with mock.patch("core.Mode_master.SetupStore", lambda profile: SetupStore(profile, folder)):
        mm = make_mode_master()
    mm.listener.sound_heard = True
    for deck in mm.decks:
        for segment in deck.segments_list:
            segment.update = lambda *args, **more: None
    return mm


@pytest.fixture
def mm(tmp_path):
    return build(tmp_path)


def cues(*wanted, **more):
    """(scene, duration) for each cue."""
    return {"name": more.get("name", "Friday night"), "loop": more.get("loop", True),
            "cues": [{"scene": f"place:{scene}", "duration": seconds, "fade": "smooth", "time": more.get("time", 0.5)}
                     for scene, seconds in wanted]}


def wait(mm, seconds, log=None):
    """The frames of the real loop, without music. `log` gets (time, cue number, scene) at each change."""
    for step in range(round(seconds / DT)):
        mm.decks.draw(DT, mm.profiler)
        mm.cues.advance(DT)
        now = (mm.cues.state()["number"], mm._storage_place)
        if log is not None and (not log or log[-1][1:] != now):
            log.append((round((step + 1) * DT, 1), *now))


def test_five_cues_in_the_right_order_and_on_time(mm):
    kept = mm.cues.save(cues(("Free", 3), ("Test Day", 4), ("Test Day Room", 2), ("Free", 5), ("Test Day", 3)))
    assert mm.cues.run(kept["id"]) == ""
    log = []
    wait(mm, 19, log)
    assert [(n, s) for _, n, s in log] == [(1, "Free"), (2, "Test Day"), (3, "Test Day Room"), (4, "Free"),
                                           (5, "Test Day"), (1, "Free")]
    for (at, *_), due in zip(log[1:], (3, 7, 9, 14, 17)):
        assert abs(at - due) <= 0.21


def test_nothing_moves_before_run(mm):
    mm.cues.save(cues(("Test Day", 1), ("Test Day Room", 1)))
    wait(mm, 5)
    assert mm._storage_place == "Free" and mm.cues.state()["cue"] is None


def test_a_cue_without_a_duration_waits_for_go(mm):
    mm.cues.save(cues(("Test Day", 0), ("Test Day Room", 0)))
    mm.cues.run()
    wait(mm, 60)
    assert mm.cues.state()["number"] == 1 and mm.cues.state()["waits"]
    assert mm.decks.hidden._storage_place == "Test Day Room"      # the coming one is ready to be seen
    look = [s.activ_mode for s in mm.decks.hidden.segments_list]
    assert mm.cues.go() == ""
    assert mm._storage_place == "Test Day Room" and [s.activ_mode for s in mm.segments_list] == look
    wait(mm, 1)
    assert mm.cues.back() == "" and mm._storage_place == "Test Day"


def test_a_scene_that_is_clicked_pauses_the_list_and_resume_brings_the_cue_back(mm):
    mm.cues.save(cues(("Test Day", 10), ("Free", 10)))
    mm.cues.run()
    wait(mm, 4)
    assert mm.cues.play_by_hand("Test Day Room") == ""
    wait(mm, 30)
    state = mm.cues.state()
    assert state["paused"] and not state["running"] and mm._storage_place == "Test Day Room" and abs(state["left"] - 6) < 0.2
    assert mm.cues.run() == ""
    wait(mm, 5)
    assert mm._storage_place == "Test Day" and mm.cues.state()["number"] == 1
    wait(mm, 1.5)
    assert mm._storage_place == "Free" and mm.cues.state()["number"] == 2


def test_the_scene_on_stage_clicked_again_pauses_nothing(mm):
    mm.cues.save(cues(("Test Day", 10)))
    mm.cues.run()
    mm.cues.play_by_hand("Test Day")
    assert mm.cues.running


def test_bringing_the_coming_deck_by_hand_starts_its_cue_and_another_scene_pauses(mm):
    def ask(action, **payload):
        assert asyncio.run(mm.process_instruction({"page": "app", "action": action, "payload": payload}))["applied"]
    mm.cues.save(cues(("Test Day", 0), ("Test Day Room", 0), ("Free", 0)))
    mm.cues.run()
    wait(mm, 2)
    ask("deck_fade")
    assert mm.cues.running and mm.cues.state()["number"] == 2
    wait(mm, 3)
    ask("deck_load", deck=mm.decks.hidden.name, scene="Test Day")       # not the coming one
    wait(mm, 1)
    assert mm.cues.running and mm.decks.hidden._storage_place == "Test Day"      # and it is left there
    ask("deck_position", position=0 if mm.decks.hidden.name == "A" else 1)
    assert mm.cues.paused and mm.cues.state()["number"] == 2


def test_go_and_back_do_not_start_a_list_that_does_not_run(mm):
    mm.cues.save(cues(("Test Day", 1), ("Test Day Room", 1), loop=False))
    assert mm.cues.back() and mm._storage_place == "Free"
    assert mm.cues.go() == "" and mm._storage_place == "Test Day"
    wait(mm, 5)
    assert mm.cues.state()["number"] == 1 and not mm.cues.running


def test_without_loop_the_list_ends_and_the_last_scene_stays(mm):
    mm.cues.save(cues(("Test Day", 1), ("Test Day Room", 1), loop=False))
    mm.cues.run()
    wait(mm, 5)
    assert not mm.cues.running and mm.cues.note == "End of the Cue List." and mm._storage_place == "Test Day Room"


def test_a_deleted_scene_is_skipped_and_a_list_without_any_scene_stops(mm):
    mm.cues.save(cues(("Test Day", 1), ("Gone", 1), ("Free", 9)))
    mm.cues.run()
    wait(mm, 1.5)
    assert mm.cues.state()["number"] == 3 and "skipped" in mm.cues.note
    other = mm.cues.save(cues(("Gone", 1), ("Gone too", 1), name="Broken"))
    assert mm.cues.run(other["id"]) and not mm.cues.running


def test_the_clock_waits_while_the_show_is_hidden(mm):
    mm.cues.save(cues(("Test Day", 2), ("Free", 2)))
    mm.cues.run()
    mm.cues.hold(True)
    wait(mm, 10)
    assert mm.cues.state()["number"] == 1 and mm.cues.state()["held"]
    mm.cues.hold(False)
    wait(mm, 2.2)
    assert mm.cues.state()["number"] == 2


def test_old_news_of_a_blackout_does_not_hold(mm):
    mm.cues.hold(True)
    with mock.patch.object(module.time, "monotonic", return_value=module.time.monotonic() + 10):
        assert not mm.cues.held


def test_a_list_changed_while_it_runs(mm):
    kept = mm.cues.save(cues(("Test Day", 0), ("Test Day Room", 0), ("Free", 0)))
    mm.cues.run()
    mm.cues.go()
    kept["cues"].insert(0, {"scene": "place:Free", "duration": 0, "fade": "cut", "time": 0})
    kept = mm.cues.save(kept)
    assert mm.cues.state()["number"] == 3 and mm.cues.running          # still the same cue
    del kept["cues"][2]
    mm.cues.save(kept)
    wait(mm, 3)
    assert mm.cues.running and mm._storage_place == "Free" and mm.cues.state()["number"] == 3
    with pytest.raises(SetupError):
        mm.cues.delete(kept["id"])
    mm.cues.pause()
    mm.cues.delete(kept["id"])
    assert mm.cues.lists == [] and mm.cues.run()


def test_two_screens_do_not_overwrite_each_other(mm):
    kept = mm.cues.save(cues(("Free", 0)))
    mm.cues.save({**kept, "name": "Saturday"})
    with pytest.raises(SetupError):
        mm.cues.save({**kept, "name": "Sunday"})
    with pytest.raises(SetupError):
        mm.cues.save(cues(("Free", 0), name="Saturday"))
    assert [one["name"] for one in mm.cues.lists] == ["Saturday"]


@pytest.mark.parametrize("bad", [
    None, {}, {"name": "", "cues": []}, {"name": "x", "cues": [{}]}, {"name": "x", "cues": [{"scene": 3}]},
    {"name": "x", "cues": [{"scene": "place:Free", "fade": "nothing"}]},
    {"name": "x", "cues": [{"scene": "place:Free", "duration": -1}]},
    {"name": "x", "cues": [{"scene": "place:Free", "duration": float("nan")}]},
    {"name": "x", "cues": [{"scene": "place:Free", "time": "2"}]},
    {"name": "x", "cues": [{"scene": "place:Free", "time": True}]},
])
def test_a_strange_list_is_refused(bad):
    with pytest.raises(SetupError):
        parse_list(bad)


def test_the_lists_are_there_after_a_restart_and_a_broken_one_stops_nothing(tmp_path):
    mm = build(tmp_path)
    kept = mm.cues.save(cues(("Free", 90)))
    mm.setup.save("cue_lists", mm.setup.get("cue_lists") + ["rubbish", {"name": "x"}])
    assert build(tmp_path).cues.lists == [kept]


@pytest.mark.parametrize("running", [True, False])
def test_after_a_crash_the_same_cue_comes_back_on_the_same_clock(tmp_path, running):
    mm = build(tmp_path / "setup")
    mm.cues.save(cues(("Free", 5), ("Test Day", 100), ("Test Day Room", 0)))
    keeper = ShowKeeper(str(tmp_path), mm)
    mm.cues.run()
    wait(mm, 25)
    if not running:
        mm.cues.play_by_hand("Test Day Room")
        wait(mm, 1)
    mm.cues._began = 0.0
    show_memory.write(show_memory.show_file(tmp_path), keeper._show())
    effects = {deck.name: [s.activ_mode for s in deck.segments_list] for deck in mm.decks}
    again = build(tmp_path / "setup")
    assert ShowKeeper(str(tmp_path), again).restored
    before, after = mm.cues.state(), again.cues.state()
    assert after["number"] == 2 and after["running"] is running and after["paused"] is not running
    assert abs(after["left"] - before["left"]) < 2
    assert again.decks.live.name == mm.decks.live.name and again._storage_place == mm._storage_place
    assert again.decks.hidden._storage_place == mm.decks.hidden._storage_place
    assert {deck.name: [s.activ_mode for s in deck.segments_list] for deck in again.decks} == effects
    if not running:
        assert again.cues.run() == "" and again._storage_place == "Test Day"


def test_a_cue_that_ended_during_the_crash_is_still_seen_again(tmp_path):
    mm = build(tmp_path / "setup")
    mm.cues.save(cues(("Test Day", 20), ("Free", 20)))
    mm.cues.run()
    values = {**mm.cues.memory(), "began": 0}
    mm.cues.put_back(values)
    assert mm.cues.state()["number"] == 1 and mm.cues.state()["left"] == module.MIN_LEFT_S


def test_nothing_is_written_while_a_cue_plays(mm):
    mm.cues.save(cues(("Test Day", 100)))
    mm.cues.run()
    clock = [1000.0]
    with mock.patch.object(module.time, "time", lambda: clock[0]):
        seen = []
        for _ in range(50):
            wait(mm, DT)
            clock[0] += DT
            seen.append(mm.cues.memory())
    assert all(values == seen[0] for values in seen)


def test_run_after_the_end_starts_again_from_the_first_cue(mm):
    mm.cues.save(cues(("Test Day", 1), ("Test Day Room", 1), loop=False))
    mm.cues.run()
    wait(mm, 5)
    assert mm.cues.state()["cue"] is None and mm.cues.note == "End of the Cue List."     # the button says Run again
    assert mm.cues.run() == ""
    wait(mm, 0.5)
    assert mm.cues.running and mm._storage_place == "Test Day" and mm.cues.state()["number"] == 1


def test_a_cue_deleted_while_it_plays_gives_way_to_the_next_one(mm):
    kept = mm.cues.save(cues(("Test Day", 60), ("Test Day Room", 60), ("Free", 60), loop=False))
    mm.cues.run()
    wait(mm, 3)
    del kept["cues"][0]
    kept = mm.cues.save(kept)
    wait(mm, 1)
    assert mm.cues.running and mm._storage_place == "Test Day Room" and mm.cues.state()["number"] == 1
    assert "deleted" in mm.cues.note and mm.cues.state()["left"] > 58
    mm.cues.run(cue=kept["cues"][1]["id"])
    wait(mm, 1)
    del kept["cues"][1]
    mm.cues.save(kept)
    wait(mm, 1)
    assert not mm.cues.running and mm.cues.note == "End of the Cue List."       # it was the last one


def test_a_double_press_on_go_is_one_go(mm):
    mm.cues.save(cues(("Free", 0), ("Test Day", 0), ("Test Day Room", 0)))
    mm.cues.run()
    wait(mm, 2)
    assert mm.cues.go() == ""
    wait(mm, 0.3)
    assert mm.cues.go() == "" and mm.cues.state()["number"] == 2
    wait(mm, 1)
    assert mm.cues.go() == "" and mm.cues.state()["number"] == 3
