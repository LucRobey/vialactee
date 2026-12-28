"""tests/test_live.py - The light played by hand (core/ByHand.py), on the real Mode_master."""
import asyncio
from unittest import mock

import pytest

import connectors.App_Door  # noqa: F401  registers the actions
import core.ByHand as ByHand
import core.PanelCommands as PanelCommands
from core.CueList import OF_THE_APP
from core.SetupStore import SetupStore
from core.ShowKeeper import ShowKeeper
from core.ScenePlay import effects_of
from tests.test_storage_places import FPS, make_mode_master, show

DT = 1 / FPS


@pytest.fixture
def mm(tmp_path):
    with mock.patch("core.Mode_master.SetupStore", lambda profile: SetupStore(profile, tmp_path)):
        yield make_mode_master()


def act(mm, action, **payload):
    return asyncio.run(mm.process_instruction({"page": "app", "action": action, "payload": payload}))


def on_strips(deck):
    return {s.id: s.target_mode_name if s.is_in_transition else s.activ_mode for s in deck.segments_list}


def play(mm, seconds, music):
    for _ in range(round(seconds * FPS)):
        mm.decks.draw(DT, mm.profiler)
        mm.decks.change_looks(DT, next(music))
        mm.cues.advance(DT)


def evening(mm, seconds=60):
    names = [name for name in mm._storage_places if name != "Free"]
    saved = mm.cues.save({"name": "Evening", "loop": True, "cues": [
        {"scene": OF_THE_APP + name, "duration": seconds, "fade": "smooth", "time": 1} for name in names[:3]]})
    assert mm.cues.run(saved["id"]) == ""
    return names


def test_an_effect_goes_on_its_strips_and_the_others_keep_theirs(mm):
    before = on_strips(mm.decks.live)
    some = list(before)[:3]
    for name, effect in effects_of(mm.segments_list).items():
        assert act(mm, "live_effect", effect=name, strips=some)["applied"]
        now = on_strips(mm.decks.live)
        assert now == {s: name if effect.room or s in some else before[s] for s in before}
        before = now
    assert ByHand.state(mm)["on"] and mm._storage_place == ""


@pytest.mark.parametrize("payload", [{}, {"effect": "Nothing", "strips": ["v1"]}, {"effect": "Off", "strips": ["v1"]},
                                     {"effect": "Rainbow"}, {"effect": "Rainbow", "strips": []},
                                     {"effect": "Rainbow", "strips": ["v1", "gone"]}, {"effect": "Rainbow", "strips": [{}]}])
def test_a_strange_wish_changes_nothing(mm, payload):
    evening(mm)
    before = on_strips(mm.decks.live)
    answer = act(mm, "live_effect", **payload)
    assert not answer["applied"] and answer["message"]
    assert on_strips(mm.decks.live) == before and mm.decks.live.by_hand is None and mm.cues.running


def test_a_broken_effect_is_refused(mm):
    mm.broken_effects.add("Rainbow", "v1", "test")
    assert "broke" in act(mm, "live_effect", effect="Rainbow", strips=["v1"])["message"]
    assert mm.decks.live.by_hand is None


def test_nothing_changes_by_itself_for_an_hour(mm):
    music = show(seed=5)
    play(mm, 20, music)
    mm.transitions.request_next()       # a change waits for its beat: it must not come after the touch
    assert act(mm, "live_effect", effect="Metronome", strips=["v1"])["applied"]
    assert act(mm, "live_colors", colors="Solar Ember")["applied"]
    play(mm, 5, music)                  # a change that was half way has ended
    look = on_strips(mm.decks.live)
    assert look["v1"] == "Metronome"
    for _ in range(60):
        play(mm, 60, music)
        assert on_strips(mm.decks.live) == look
        assert mm.mood.get_status().target_palette == "Solar Ember"


def test_the_cue_list_waits_and_comes_back_with_its_time_left(mm):
    evening(mm)
    music = show(seed=6)
    play(mm, 20, music)
    cue, left, scene = mm.cues.state()["cue"], mm.cues.state()["left"], mm._storage_place
    act(mm, "live_effect", effect="Rainbow", strips=["v1"])
    play(mm, 100, music)
    state = mm.cues.state()
    assert state["paused"] and (state["cue"], state["left"]) == (cue, left)
    assert act(mm, "live_back")["applied"]
    play(mm, 5, music)
    state = mm.cues.state()
    assert state["running"] and state["cue"] == cue and state["left"] == pytest.approx(left - 5, abs=0.2)
    assert mm._storage_place == scene and not ByHand.state(mm)["on"]


def test_a_list_that_was_already_paused_stays_paused(mm):
    names = evening(mm)
    music = show(seed=7)
    play(mm, 10, music)
    act(mm, "deck_play", scene=names[4])
    play(mm, 5, music)
    act(mm, "live_hold")
    act(mm, "live_back")
    play(mm, 5, music)
    assert mm._storage_place == names[4] and mm.cues.paused and not mm.cues.running


def test_back_to_the_scene_and_its_colours(mm):
    assert PanelCommands.start_storage_place(mm, "Test Day") == ""
    music = show(seed=8)
    act(mm, "live_colors", colors="Neon Acid")
    play(mm, 1, music)
    assert ByHand.state(mm) == {"on": True, "color": "Neon Acid"}
    act(mm, "live_back")
    play(mm, 5, music)
    assert mm._storage_place == "Test Day" and ByHand.state(mm) == {"on": False, "color": ""}


def test_any_scene_ends_it_and_gives_the_colours_back(mm):
    deck = mm.decks.live
    act(mm, "live_colors", colors="Neon Acid")
    assert mm.decks.load(deck, "Test Day") == ""
    assert deck.by_hand is None and deck.mood.get_status().auto_scene


def test_the_colours_of_a_person(mm):
    item = act(mm, "color_list_save", item={"name": "Mine", "colors": ["#ff0000"] * 4})["item"]
    assert act(mm, "live_colors", colors=item["id"])["applied"]
    play(mm, 1, show(seed=9))
    assert (mm.mood.colors().round() == (255, 0, 0)).all()
    assert not act(mm, "live_colors", colors="gone")["applied"]
    assert act(mm, "live_colors", colors="")["applied"] and ByHand.state(mm)["color"] == ""


def test_a_scene_changed_or_deleted_meanwhile_does_not_touch_the_light(mm):
    item = act(mm, "scene_save", item={"name": "Mine", "strip_effects": {"Rainbow": "normal"}})["item"]
    music = show(seed=10)
    act(mm, "scene_play", id=item["id"])
    play(mm, 5, music)
    act(mm, "live_effect", effect="Metronome", strips=[s.id for s in mm.segments_list])
    item = act(mm, "scene_save", item={**item, "strip_effects": {"Middle Bar": "normal"}})["item"]
    play(mm, 60, music)
    assert set(on_strips(mm.decks.live).values()) == {"Metronome"}
    assert not act(mm, "deck_new_look", deck=mm.decks.live.name)["applied"] and not act(mm, "new_look")["applied"]
    assert act(mm, "scene_delete", id=item["id"])["applied"]
    assert act(mm, "live_back")["applied"]
    play(mm, 5, music)
    assert mm._storage_place == "Free"


def test_a_scene_asked_for_during_a_fade_does_not_come_after_the_touch(mm):
    music = show(seed=11)
    act(mm, "deck_play", scene="Test Day")
    play(mm, 0.5, music)
    act(mm, "deck_play", scene="Room Effects")
    act(mm, "live_effect", effect="Rainbow", strips=[s.id for s in mm.segments_list])
    play(mm, 10, music)
    assert set(on_strips(mm.decks.live).values()) == {"Rainbow"} and mm.decks.at_rest


def test_it_comes_back_after_a_restart(tmp_path):
    folder = tmp_path / "memory"
    with mock.patch("core.Mode_master.SetupStore", lambda profile: SetupStore(profile, tmp_path)):
        mm = make_mode_master()
        evening(mm)
        play(mm, 10, show(seed=12))
        act(mm, "live_effect", effect="Rainbow", strips=["v1", "v2"])
        act(mm, "live_colors", colors="Deep Ocean")
        play(mm, 5, show(seed=13))
        cue = mm.cues.state()["cue"]
        import light_guard.show_memory as show_memory
        assert show_memory.write(show_memory.show_file(folder), ShowKeeper(str(folder), mm)._show())
        again = make_mode_master()
        assert ShowKeeper(str(folder), again).restored
    assert on_strips(again.decks.live) == on_strips(mm.decks.live)
    assert ByHand.state(again) == {"on": True, "color": "Deep Ocean"} and again.cues.paused
    play(again, 60, show(seed=14))
    assert on_strips(again.decks.live) == on_strips(mm.decks.live)
    act(again, "live_back")
    assert again.cues.running and again.cues.state()["cue"] == cue
