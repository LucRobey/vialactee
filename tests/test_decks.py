"""tests/test_decks.py - Deck A, Deck B and the crossfader (core/Decks.py), on the real Mode_master."""
import asyncio
from types import SimpleNamespace
from unittest import mock

import numpy as np
import pytest

import core.DeskCommands  # noqa: F401  registers the actions
from core.Decks import ANY, ANY_TECHNIQUES, CUT, FADES, HURRY_S, SMOOTH, SOFT, SOFT_TECHNIQUES, MixTable
from core.SetupStore import SetupStore
from modes.Mode import Mode
from tests.test_storage_places import make_mode_master

DT = 1 / 30
PLACES = ("Pillars Pulse", "Calm Waves", "Test Day")


@pytest.fixture
def mm(tmp_path):
    with mock.patch("core.Mode_master.SetupStore", lambda profile: SetupStore(profile, tmp_path)):
        yield make_mode_master()


def paint(mm, a=100, b=200):
    """One steady colour on each deck: these tests look at the crossfader, not at the effects."""
    mm.listener.luminosite, mm.listener.sound_heard = 1.0, True
    mm.calm.advance = lambda dt, heard: False
    mm.calm.cover = 0.0
    for deck, level in ((mm.decks.a, a), (mm.decks.b, b)):
        for segment in deck.segments_list:
            segment.update = lambda status, blend, dt, segment=segment, level=level: segment.leds.__setitem__(
                segment.indexes, level)


def frames(mm, seconds, dt=DT):
    for _ in range(round(seconds / dt)):
        mm.decks.draw(dt, mm.profiler)


def lamps(mm):
    return np.concatenate([np.asarray(strip) for strip in mm.leds_list])


def places(mm):
    return [name for name in mm._storage_places if name != "Free"][:3]


def effects(deck):
    return [segment.activ_mode for segment in deck.segments_list]


def test_a_scene_is_prepared_on_the_free_deck_and_no_lamp_changes(mm):
    paint(mm)
    frames(mm, 0.1)
    before, playing = lamps(mm).copy(), effects(mm.decks.a)
    assert (before == 100).all()
    assert mm.decks.load(mm.decks.b, places(mm)[0]) == ""
    assert mm.decks.new_look(mm.decks.b) == ""
    frames(mm, 1.0)
    assert (lamps(mm) == before).all() and effects(mm.decks.a) == playing
    assert mm.decks.b._storage_place == places(mm)[0] and mm._storage_place == "Free"


def test_what_the_free_deck_holds_is_what_its_scene_allows(mm):
    for name in places(mm):
        assert mm.decks.b.load(name) == ""
        for _ in range(20):
            mm.decks.b.draw_look()
            for segment in mm.decks.b.segments_list:
                allowed = [layer.allowed or (layer.effect,) for layer in mm._storage_places[name].layers]
                assert any(segment.activ_mode in names for names in allowed) or ("AUTO",) in allowed


def test_a_fade_goes_from_one_deck_to_the_other_in_its_time(mm):
    paint(mm)
    mm.decks.load(mm.decks.b, places(mm)[0])
    look = effects(mm.decks.b)
    mm.decks.fade_to(mm.decks.b, SMOOTH, 2.0)
    assert mm.decks.live is mm.decks.b and mm.transitions is mm.decks.b.transitions
    assert mm._storage_place == places(mm)[0]
    seen = []
    for _ in range(59):
        frames(mm, DT)
        seen.append(int(lamps(mm)[0, 0]))
    assert seen == sorted(seen) and 100 < seen[20] < 200 and mm.decks.fade is not None
    frames(mm, 0.1)
    assert (lamps(mm) == 200).all() and mm.decks.at_rest and effects(mm.decks.b) == look


def test_cut_is_at_once(mm):
    paint(mm)
    mm.decks.fade_to(mm.decks.b, CUT, 5.0)
    frames(mm, DT)
    assert (lamps(mm) == 200).all()


def test_the_crossfader_by_hand_is_a_plain_mix_and_changes_the_deck_on_stage_at_the_middle(mm):
    paint(mm)
    for position, level, name in ((0.25, 125, "A"), (0.75, 175, "B"), (0.4, 140, "A"), (1.0, 200, "B")):
        mm.decks.move(position)
        frames(mm, DT)
        assert abs(int(lamps(mm)[7, 1]) - level) <= 1 and mm.decks.live.name == name
    mm.decks.move(0.6)      # now from Deck B
    frames(mm, DT)
    assert abs(int(lamps(mm)[7, 1]) - 160) <= 1


def test_a_fade_from_the_middle_goes_on_from_the_picture_that_is_there(mm):
    paint(mm)
    mm.decks.move(0.3)
    frames(mm, DT)
    mm.decks.fade_to(mm.decks.b, "explosion", 1.0)
    frames(mm, DT)
    assert 130 <= lamps(mm)[0, 0] <= 135
    frames(mm, 1.1)
    assert (lamps(mm) == 200).all()


@pytest.mark.parametrize("technique", ANY_TECHNIQUES)
def test_every_fade_starts_and_ends_on_the_right_picture(mm, technique):
    paint(mm)
    mm.decks.fade_to(mm.decks.b, technique, 0.5)
    assert mm.decks.fade.technique == technique
    with mock.patch.object(mm.decks._mix._guard, "__exit__", None, create=True):
        frames(mm, 0.4)
    frames(mm, 0.3)
    assert (lamps(mm) == 200).all()


def test_a_fade_that_fails_becomes_a_plain_mix(mm):
    paint(mm)
    mm.decks._mix._blend = mock.Mock(side_effect=ValueError("no fade"))
    mm.decks.fade_to(mm.decks.b, "spiral", 1.0)
    frames(mm, 0.5)
    assert 140 <= lamps(mm)[0, 0] <= 160
    frames(mm, 0.6)
    assert (lamps(mm) == 200).all()


def test_the_choices_of_the_everyday_page(mm):
    assert set(SOFT_TECHNIQUES) < set(ANY_TECHNIQUES) and {SMOOTH, SOFT, ANY, CUT} < set(FADES)
    assert {mm.decks._technique(SOFT) for _ in range(300)} == set(SOFT_TECHNIQUES)
    assert mm.decks._technique(SMOOTH) == "fade_in_out"


def test_a_scene_asked_for_during_a_fade_comes_right_after_without_a_jump(mm):
    paint(mm)
    first, second, third = places(mm)
    assert mm.decks.play(first, SMOOTH, 20.0) == ""
    frames(mm, 1.0)
    before = int(lamps(mm)[0, 0])
    assert mm.decks.play(second, SMOOTH, 1.0) == mm.decks.play(third, SMOOTH, 1.0) == ""
    frames(mm, DT)
    assert abs(int(lamps(mm)[0, 0]) - before) < 25      # no jump
    assert mm.decks.a._storage_place == "Free"          # still seen: it is not touched yet
    frames(mm, HURRY_S + 0.1)
    assert mm._storage_place == third and mm.decks.live is mm.decks.a       # the last one asked for wins
    frames(mm, 1.2)
    assert mm.decks.at_rest and (lamps(mm) == 100).all()


def test_an_unknown_scene_changes_nothing(mm):
    assert "No scene" in mm.decks.play("Nowhere") and mm.decks.at_rest
    assert mm.decks.load(mm.decks.b, "Nowhere") != "" and mm.decks.b._storage_place == "Free"


def test_only_the_deck_on_stage_changes_its_look_by_itself(mm):
    from core.TransitionBridge import build_music_snapshot
    paint(mm)
    music, asked = build_music_snapshot(mm.listener), []
    for deck in mm.decks:
        deck.transitions.update = lambda dt, music, deck=deck: asked.append(deck.name)
    mm.decks.change_looks(DT, music)
    assert asked == ["A"]
    mm.decks.fade_to(mm.decks.b, SMOOTH, 1.0)
    mm.decks.change_looks(DT, music)
    assert asked == ["A"]       # nobody during a fade
    frames(mm, 1.1)
    mm.decks.change_looks(DT, music)
    assert asked == ["A", "B"]


def test_hold_stays_when_the_other_deck_comes(mm):
    mm.transitions.set_locked(True)
    mm.decks.fade_to(mm.decks.b)
    assert mm.transitions.get_status().is_locked and mm.transitions is mm.decks.b.transitions


def test_each_deck_has_its_own_colours(mm):
    drawn = {}
    for deck in mm.decks:
        for segment in deck.segments_list:
            segment.update = lambda status, blend, dt, name=deck.name: drawn.__setitem__(name, Mode._mood_colors)
    frames(mm, DT)
    assert drawn["A"] is mm.decks.a.mood.colors() and drawn["B"] is mm.decks.b.mood.colors()
    assert drawn["A"] is not drawn["B"]


def test_an_effect_that_breaks_on_one_deck_is_left_out_on_both(mm):
    mm.decks.b.broken_effects.add("Rainbow", "a strip", "it broke")
    assert "Rainbow" in mm.broken_effects and all(deck.broken_effects.changed for deck in mm.decks)
    mm.leds_list = []
    asyncio.run(mm.update())
    assert not any(deck.broken_effects.changed for deck in mm.decks)
    for _ in range(30):
        mm.decks.b.draw_look()
        assert "Rainbow" not in effects(mm.decks.b)


def test_a_room_effect_on_one_deck_and_strips_on_the_other(mm):
    room = "Test Day Room"
    assert mm.decks.load(mm.decks.b, room) == ""
    assert len(set(effects(mm.decks.b))) == 1 and mm.decks.b._use_global_modes and not mm._use_global_modes
    mm.decks.fade_to(mm.decks.b, CUT)
    assert mm._use_global_modes and mm._storage_place == room


def test_the_pictures_of_both_decks(mm):
    paint(mm)
    frames(mm, DT)
    light = np.frombuffer(mm.decks.pictures(), np.uint8)
    half = len(light) // 2
    assert half == 3 * len(lamps(mm)) and (light[:half] == 100).all() and (light[half:] == 200).all()


def test_the_fade_of_the_desk_is_kept_and_a_strange_one_is_not_used(mm):
    def ask(action, **payload):
        return asyncio.run(mm.process_instruction({"page": "app", "action": action, "payload": payload}))
    assert mm.decks.saved_fade() == {"fade": "smooth", "time": 2.0}
    assert ask("desk_set", fade="soft")["applied"] and ask("desk_set", time=5)["applied"]
    assert mm.decks.saved_fade() == {"fade": "soft", "time": 5}
    for bad in ({"fade": "nothing"}, {"time": -1}, {"time": "2"}, {"time": 61}, {"time": float("nan")}):
        assert not ask("desk_set", **bad)["applied"]
    mm.setup.save("desk", {"fade": 3, "time": None})
    assert mm.decks.saved_fade() == {"fade": "smooth", "time": 2.0}
    assert not ask("deck_position", position=2)["applied"] and not ask("deck_fade", deck="C")["applied"]
    assert not ask("deck_load", deck="B")["applied"] and not ask("deck_play")["applied"]


def test_a_wipe_goes_the_same_way_on_a_strip_wired_backwards():
    """AXIOM-03: the crossfader sees every strip as the effects do."""
    def mixed(numbers):
        leds, segment = np.zeros((10, 3), np.uint8), SimpleNamespace(indexes=numbers, coords_array=np.zeros((10, 2)))
        segment.leds = leds
        def wipe(old, new, progress, technique, places):
            old[:5] = new[:5]
        deck = SimpleNamespace(strips=[leds], segments_list=[segment], pictures=[leds], transitions=SimpleNamespace(blend=wipe))
        coming = SimpleNamespace(pictures=[np.full((10, 3), 200, np.uint8)])
        return MixTable(deck).blend(deck, coming, 0.5, "wipe")[0][:, 0].tolist()

    assert mixed(list(range(10))) == [200] * 5 + [0] * 5
    assert mixed(list(range(9, -1, -1))) == [0] * 5 + [200] * 5
