"""When it comes up, in the app: the saved places, the energy of the music, and what the pages ask (core/When*.py, core/Moment.py)."""
from types import SimpleNamespace

import pytest

from core.DeskCommands import desk_state
from core.Moment import Moment
from core.SceneShape import TRANSITIONS
from core.SetupStore import SetupStore
from core.WhenBook import EFFECTS, SECTION, WhenBook
from core.WhenCommands import hears
from tests.test_scenes import ask, draws, frame, groove, mm, on_stage, saved, settle, show  # noqa: F401
from transitions.api import When, transition_places


# ---- calm, normal, strong ------------------------------------------------------------

def heard(levels, moment=None):
    moment, answers = moment or Moment(), []
    for energy, seconds in levels:
        for _ in range(int(seconds * 30)):
            moment.advance(1 / 30, energy)
            answers.append(moment.now)
    return answers, moment


def test_the_energy_is_compared_with_the_music_itself():
    for low, high in ((0.2, 0.4), (0.6, 0.8)):      # a quiet song and a loud one
        answers, _ = heard([(low, 60), (high, 30)])
        assert answers[-1] == 1
        answers, _ = heard([(high, 60), (low, 30)])
        assert answers[-1] == -1


def test_a_steady_song_stays_normal_and_nothing_is_said_too_early():
    answers, moment = heard([(0.7, 19)])
    assert not moment.known and set(answers) == {0}
    answers, moment = heard([(0.5 + 0.03 * (turn % 2), 10) for turn in range(20)])
    assert moment.known and set(answers) == {0}


def test_a_silence_does_not_count():
    _, moment = heard([(0.3, 60), (0.7, 20)])
    assert moment.now == 1
    for _ in range(3000):
        moment.advance(1 / 30, 0.0, silent=True)
    assert moment.now == 1


# ---- the places ------------------------------------------------------------------------

def test_a_moved_effect_is_kept_and_its_first_place_comes_back(tmp_path):
    book = WhenBook(SetupStore("full", tmp_path))
    first = book.effects["Rainbow"]
    assert book.move(EFFECTS, "Rainbow", {"style": 2, "moment": 1}) == When(2, 1)
    again = WhenBook(SetupStore("full", tmp_path))
    assert again.effects["Rainbow"] == When(2, 1)
    assert again._setup.get(SECTION)[EFFECTS] == {"Rainbow": {"style": 2, "moment": 1}}, "only what differs"
    assert again.move(EFFECTS, "Rainbow", None) == first
    assert again._setup.get(SECTION)[EFFECTS] == {}


def test_a_broken_place_in_the_file_is_left_out(tmp_path):
    store = SetupStore("full", tmp_path)
    store.save(SECTION, {"effects": {"Rainbow": {"style": 9}, "Gone": {"style": 1}, "Metronome": {"style": -1}}, "transitions": 3})
    book, first = WhenBook(store), WhenBook(SetupStore("full", tmp_path / "other"))
    assert book.effects == {**first.effects, "Metronome": When(-1)}
    assert book.transitions == transition_places()


def test_the_app_moves_one_and_every_deck_follows(mm):
    answer = ask(mm, "when_set", kind="effects", name="Rainbow", place={"style": 2, "moment": 1, "techno": None})
    assert answer["applied"] and answer["place"] == {"style": 2, "moment": 1, "techno": None}
    assert all(deck.transitions._manager.when.effects["Rainbow"] == When(2, 1) for deck in mm.decks)
    book = ask(mm, "scene_book")
    assert next(e for e in book["effects"] if e["name"] == "Rainbow")["when"] == answer["place"]
    assert ask(mm, "when_set", kind="effects", name="Rainbow", place=answer["before"])["place"] == answer["before"]
    assert ask(mm, "when_set", kind="transitions", name="collider", place={"style": -2, "moment": 0})["applied"]
    assert all(deck.transitions._manager.when.transitions["collider"] == When(-2) for deck in mm.decks)
    for kind, name, place in (("effects", "Gone", {}), ("walls", "Rainbow", {}), ("effects", "Rainbow", {"style": 3}),
                              ("effects", "Rainbow", {"moment": True}), ("effects", "Rainbow", "left"), ("transitions", "box_wipe", {})):
        assert not ask(mm, "when_set", kind=kind, name=name, place=place)["applied"]


def test_the_transitions_that_a_scene_alone_can_name_are_not_on_the_map(mm):
    listed = {t["name"]: t["when"] for t in ask(mm, "scene_book")["transitions"]}
    assert set(listed) == set(TRANSITIONS)
    assert {name for name, when in listed.items() if when is not None} == set(transition_places())


def test_what_would_come_up(mm):
    strong, calm = (ask(mm, "when_chances", style=style, moment=moment) for style, moment in (("techno", 1), ("rock and roll", -1)))
    assert strong["effects"]["Hyper Strobe"] > 5 * calm["effects"]["Hyper Strobe"]
    for answer in (strong, calm):
        assert sum(answer["effects"].values()) == pytest.approx(2)       # strips and rooms, each kind alone
        assert sum(answer["transitions"].values()) == pytest.approx(1)
    assert not ask(mm, "when_chances", style="polka", moment=0)["applied"]


# ---- the scenes --------------------------------------------------------------------------

def share(looks, effect):
    return sum(any(p.effect == effect for p in look.parts) for look in looks) / len(looks)


def test_a_scene_follows_the_style_and_the_energy_as_much_as_it_lets_them(mm):
    for name, place in (("Rainbow", (-2, -1)), ("Middle Bar", (2, 1)), ("Metronome", (0, 0)), ("Shining Stars", (0, 0))):
        ask(mm, "when_set", kind="effects", name=name, place={"style": place[0], "moment": place[1]})
    scene = {"strip_effects": dict.fromkeys(("Rainbow", "Middle Bar", "Metronome", "Shining Stars"), "normal"), "max_effects": 2}
    strong, calm = draws(mm, scene, style="techno", moment=1), draws(mm, scene, style="rock and roll", moment=-1)
    assert share(strong, "Middle Bar") > 3 * share(calm, "Middle Bar") > 0
    assert share(calm, "Rainbow") > 3 * share(strong, "Rainbow") > 0
    deaf = [share(draws(mm, {**scene, "lead": 0}, style="techno", moment=moment), "Middle Bar") for moment in (-1, 1)]
    assert abs(deaf[0] - deaf[1]) < 0.1


def test_party_and_calm_in_a_rule_follow_the_map(mm):
    ask(mm, "when_set", kind="effects", name="Rainbow", place={"style": 0, "moment": 1})
    ask(mm, "when_set", kind="effects", name="Middle Bar", place={"style": 0, "moment": -1})
    rules = saved(mm, "combination", name="No mix", kind="rules",
                  rules=[{"a": "party", "a_on": "", "verdict": "never", "b": "calm", "b_on": "", "when": "same"}])
    scene = {"strip_effects": dict.fromkeys(("Rainbow", "Middle Bar"), "normal"), "combinations": [rules["id"]]}
    assert all(len({p.effect for p in look.parts}) == 1 for look in draws(mm, scene))


# ---- what the Scene List says and does ---------------------------------------------------------

def test_the_state_says_what_is_heard(mm):
    mm.listener.sound_heard, mm.listener.context, mm.listener.signals.style = True, SimpleNamespace(), None
    assert hears(mm) == {"style": "", "moment": None, "counts": True}
    mm.listener.signals.style = "techno"
    heard([(0.3, 60), (0.7, 20)], mm.moment)
    assert hears(mm) == {"style": "techno", "moment": 1, "counts": True}
    mm.listener.sound_heard = False
    assert hears(mm) is None


def test_each_effect_playing_says_why(mm):
    up = [s.id for s in mm.segments_list if s.orientation == "vertical"]
    scene = saved(mm, **groove())
    ask(mm, "scene_play", id=scene["id"])
    settle(mm, show(seed=1), 9.0)
    assert on_stage(mm, up) == {"Power Bar"}
    playing = {p["effect"]: p for p in desk_state(mm)["decks"][mm.decks.live.name]["playing"]}
    assert playing.pop("Power Bar")["fixed"]
    for name, item in playing.items():
        assert not item["fixed"] and item["when"]["style"] == mm.when.effects[name].style


def test_only_skip_it_now(mm):
    scene, music = saved(mm, name="Two", strip_effects={"Rainbow": "normal", "Middle Bar": "normal"}, max_effects=1), show(seed=4)
    ask(mm, "scene_play", id=scene["id"])
    settle(mm, music, 9.0)
    every = [s.id for s in mm.segments_list]
    for _ in range(4):
        effect, = on_stage(mm, every)
        assert ask(mm, "effect_skip", effect=effect)["applied"]
        for _ in range(400):
            frame(mm, next(music))
        assert effect not in on_stage(mm, every)
    alone = saved(mm, name="One", strip_effects={"Rainbow": "normal"}, max_effects=1)
    ask(mm, "scene_play", id=alone["id"])
    settle(mm, music, 9.0)
    assert "nothing to play in place of Rainbow" in ask(mm, "effect_skip", effect="Rainbow")["message"]
    assert not ask(mm, "effect_skip")["applied"]
