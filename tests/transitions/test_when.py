"""When an effect or a transition comes up: the style and the energy of the music in the draw (transitions/when.py)."""
import json
import random
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from config.coherence_loader import load_coherence_config
from core.TransitionBridge import build_mode_profiles, build_music_snapshot, effect_places
from transitions.api import (
    SHARP_TRANSITIONS, DrawnLook, InstallationSnapshot, MusicSnapshot, SceneSource, SegmentDescriptor, When, chances,
    create_transition_service, transition_places, transition_shares,
)
from transitions.families import is_staggerable
from transitions.when import LARGEST_SHARE, WhenItComesUp, factors

ROOT = Path(__file__).resolve().parents[2]
MODES = json.loads((ROOT / "config" / "modes.json").read_text(encoding="utf-8"))
GROOVE = {"energy": 0.52, "salience": 0.7, "beat_trust": 0.6}
ROCK, TECHNO = "rock and roll", "techno"


def room(**infos):
    service = create_transition_service({"auto_transition_time": 1000, **infos})
    profiles = build_mode_profiles(MODES)
    names = tuple(p.name for p in profiles)
    layout = json.loads((ROOT / "config" / "segments_full.json").read_text(encoding="utf-8"))
    segments = tuple(
        SegmentDescriptor(s["name"], s["orientation"], names, "Rainbow", False, s["id"],
                          tuple(dict.fromkeys([*s.get("tags", ()), f"orientation:{s['orientation']}"])))
        for key, group in layout.items() if key.startswith("segs_") for s in group)
    service.configure(load_coherence_config({"hardware_profile": "full"}))
    service.set_installation(InstallationSnapshot(segments, profiles))
    service.set_when(effect_places(MODES), transition_places())
    return service


def drawn(service, style, moment=0, n=150):
    """Share of the strips each mode gets over n draws."""
    random.seed(3)
    count = Counter()
    manager = service._manager
    manager.when.heard, manager.when.moment = style, moment
    manager.music = MusicSnapshot(style=style, moment=moment, **GROOVE)
    for _ in range(n):
        manager.allocate_all_segments(allow_partial=False)
        res = manager.last_cast_result
        manager.memory.record(res.full_cast_by_id, res.groupings_by_zone)
        count.update(res.full_cast_by_id.values())
    return {m: c / sum(count.values()) for m, c in count.items()}


class TestPlaces(unittest.TestCase):
    PLACES = {"Band": When(-2), "Laser": When(2), "New": When(), "Wave": When(1, 0, -1), "Storm": When(0, 1), "Mist": When(0, -1)}

    def test_rock_and_electronic_pull_opposite_ways(self):
        rock, techno = chances(self.PLACES, ROCK, 0), chances(self.PLACES, TECHNO, 0)
        self.assertGreater(rock["Band"], 1)
        self.assertEqual(rock["Band"], techno["Laser"])
        self.assertEqual(rock["Laser"], techno["Band"])
        self.assertEqual(rock["New"], 1)

    def test_calm_and_strong_pull_opposite_ways(self):
        calm, strong = chances(self.PLACES, "", -1), chances(self.PLACES, "", 1)
        self.assertGreater(calm["Mist"], 1)
        self.assertEqual((calm["Mist"], calm["Storm"]), (strong["Storm"], strong["Mist"]))
        self.assertEqual(calm["Band"], 1)
        self.assertEqual(set(chances(self.PLACES, "", 0).values()), {1.0})

    def test_techno_can_have_its_own_style(self):
        self.assertLess(chances(self.PLACES, TECHNO, 0)["Wave"], 1)
        self.assertGreater(chances(self.PLACES, "electro", 0)["Wave"], 1)

    def test_pop_other_and_unknown_change_nothing(self):
        for style in ("pop", "other", "", "something new"):
            self.assertEqual(set(chances(self.PLACES, style, 0).values()), {1.0})

    def test_one_alone_never_takes_more_than_its_limit(self):
        places = {**{f"Any {i}": When() for i in range(20)}, "Strobe": When(2, 1)}
        found = chances(places, TECHNO, 1)
        self.assertAlmostEqual(found["Strobe"] / sum(found.values()), LARGEST_SHARE)
        for few in range(1, 8):
            found = chances({str(i): When(2 if i else -2, 1) for i in range(few)}, TECHNO, 1)
            self.assertTrue(all(0 < factor < 100 for factor in found.values()))

    def test_switched_off_changes_nothing(self):
        when = WhenItComesUp(enabled=False)
        when.effects = self.PLACES
        when.listen(MusicSnapshot(style=TECHNO, moment=1))
        self.assertEqual((when.log_weights(self.PLACES), when.state), ({}, "off"))
        self.assertEqual(when.transition_weights(list(when.transitions)), WhenItComesUp().transition_weights(list(when.transitions)))

    def test_factors_name_each_mode_once(self):
        self.assertEqual(factors({"Band": 0.0}, ["Band", "Band", "New"]), (("Band", 1.0), ("New", 1.0)))


class TestDraw(unittest.TestCase):
    def test_the_music_moves_the_draw_and_leaves_no_mode_out(self):
        service = room()
        rock, techno = drawn(service, ROCK, n=300), drawn(service, TECHNO, n=300)
        self.assertGreater(rock["Layer Cake"], 2 * techno["Layer Cake"])
        self.assertGreater(techno["Metronome"], 2 * rock["Metronome"])
        for shares in (rock, techno):
            self.assertEqual(len(shares), len(MODES["standard_modes"]))

    def test_strong_and_calm_music_share_the_modes_otherwise(self):
        service = room()
        calm, strong = drawn(service, "", -1, 300), drawn(service, "", 1, 300)
        places = effect_places(MODES)

        def share(shares, moment):
            return sum(part for mode, part in shares.items() if places[mode].moment == moment)

        self.assertGreater(share(strong, 1), 1.5 * share(calm, 1))
        self.assertGreater(share(calm, -1), 1.5 * share(strong, -1))

    def test_switched_off_the_draw_is_the_same_as_before(self):
        self.assertEqual(drawn(room(style_choice=False), TECHNO, 1), drawn(room(), ""))

    def test_a_change_of_the_music_never_starts_a_change(self):
        service = room()
        service.set_auto_interval(1000)
        for turn, style in enumerate((ROCK, TECHNO, "electro", "")):
            for _ in range(300):
                self.assertIsNone(service.update(1 / 30, MusicSnapshot(style=style, moment=turn % 3 - 1, **GROOVE)))

    def test_the_change_at_a_new_song_uses_the_style_known_then(self):
        service = room()
        service.update(1 / 30, MusicSnapshot(style=TECHNO, **GROOVE))
        orders = None
        for i in range(60):
            orders = orders or service.update(1 / 30, MusicSnapshot(style=TECHNO, is_song_change=i == 0, **GROOVE))
        self.assertEqual(orders.reason, "song_change")
        status = service.get_status()
        if service._manager.last_cast_result.wildcard_triggered:
            self.assertEqual(status.last_pick_style, "")
        else:
            self.assertEqual(status.last_pick_style, TECHNO)
        self.assertEqual({m for m, _ in status.last_pick}, {o.target_mode for o in orders.orders})

    def test_the_switch_and_the_summary(self):
        service = room()
        service.update(1 / 30, MusicSnapshot(style="electro", **GROOVE))
        self.assertEqual(service.get_status().style_summary(), {"heard": "electro", "state": "on", "pickStyle": "", "pick": []})
        service.set_style_choice(False)
        self.assertEqual(service.get_status().style_state, "off")

    def test_a_mode_that_a_person_does_not_want_now_stays_out(self):
        service, wanted = room(), set()
        for _ in range(60):
            service._manager.allocate_all_segments(allow_partial=False, without="Rainbow")
            self.assertNotIn("Rainbow", service._manager.last_cast_result.full_cast_by_id.values())
            service._manager.allocate_all_segments(allow_partial=False)
            wanted.update(service._manager.last_cast_result.full_cast_by_id.values())
        self.assertIn("Rainbow", wanted)


class TestTransitions(unittest.TestCase):
    def rolled(self, service, music, n=600, **options):
        random.seed(5)
        service._manager.when.listen(music)
        return [service._manager.roll_auto_transition_technique(**options)["type"] for _ in range(n)]

    def test_they_all_come_up_and_never_twice_in_a_row(self):
        rolled = self.rolled(room(), MusicSnapshot())
        self.assertEqual(set(rolled), set(transition_places()) - {"one_strip_per_bar"})
        self.assertTrue(all(a != b for a, b in zip(rolled, rolled[1:])))

    def test_the_music_moves_them(self):
        service = room()
        strong = Counter(self.rolled(service, MusicSnapshot(style=TECHNO, moment=1)))
        calm = Counter(self.rolled(service, MusicSnapshot(style=ROCK, moment=-1)))
        self.assertGreater(strong["tesla_arc"], 5 * calm["tesla_arc"])
        self.assertGreater(calm["ember_dissolve"], 5 * strong["ember_dissolve"])

    def test_a_change_of_some_strips_keeps_to_the_soft_ones_that_a_strip_can_play_alone(self):
        for technique in self.rolled(room(), MusicSnapshot(), partial=True):
            self.assertTrue(technique not in SHARP_TRANSITIONS and is_staggerable(technique), technique)

    def test_a_scene_keeps_to_its_own(self):
        service = room()
        service.set_scene(SceneSource(draw=lambda music, whole: DrawnLook({}), techniques=("iris_open", "wipe_left_to_right")))
        self.assertEqual(set(self.rolled(service, MusicSnapshot())), {"iris_open", "wipe_left_to_right"})

    def test_the_shares_add_up(self):
        shares = transition_shares(transition_places(), TECHNO, 1)
        self.assertAlmostEqual(sum(shares.values()), 1)
        self.assertEqual(set(shares), set(transition_places()))


class TestBridge(unittest.TestCase):
    def test_the_signal_and_the_moment_reach_the_snapshot(self):
        listener = SimpleNamespace(context=SimpleNamespace(), signals=SimpleNamespace(style=TECHNO))
        music = build_music_snapshot(listener, moment=1)
        self.assertEqual((music.style, music.moment), (TECHNO, 1))
        listener.signals.style = None
        self.assertEqual(build_music_snapshot(listener).style, "")

    def test_every_first_place_is_on_the_map(self):
        names = {m["name"] for kind in ("standard_modes", "global_modes") for m in MODES[kind]}
        places = effect_places(MODES)
        self.assertEqual(set(places), names)
        self.assertTrue(all("when" in m for kind in ("standard_modes", "global_modes") for m in MODES[kind]))
        for name, when in {**places, **transition_places()}.items():
            self.assertTrue(-2 <= when.style <= 2 and when.moment in (-1, 0, 1), name)
            self.assertTrue(when.techno is None or -2 <= when.techno <= 2, name)
