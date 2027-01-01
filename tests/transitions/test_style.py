"""The style of the music in the draw of the modes (transitions/style.py)."""
import json
import random
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from config.coherence_loader import load_coherence_config
from core.TransitionBridge import build_mode_profiles, build_music_snapshot
from transitions.api import InstallationSnapshot, ModeProfile, MusicSnapshot, SegmentDescriptor, create_transition_service
from transitions.style import StyleLean, factors

ROOT = Path(__file__).resolve().parents[2]
MODES = json.loads((ROOT / "config" / "modes.json").read_text(encoding="utf-8"))
GROOVE = {"energy": 0.52, "salience": 0.7, "beat_trust": 0.6}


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
    return service


def drawn(service, style, n=150):
    """Share of the strips each mode gets over n draws."""
    random.seed(3)
    count = Counter()
    manager = service._manager
    manager.style.heard = style
    manager.music = MusicSnapshot(style=style, **GROOVE)
    for _ in range(n):
        manager.allocate_all_segments(allow_partial=False)
        res = manager.last_cast_result
        manager.memory.record(res.full_cast_by_id, res.groupings_by_zone)
        count.update(res.full_cast_by_id.values())
    return {m: c / sum(count.values()) for m, c in count.items()}


class TestLean(unittest.TestCase):
    def setUp(self):
        self.lean = StyleLean()
        self.lean.set_modes([ModeProfile("Band", style=-2), ModeProfile("Laser", style=2), ModeProfile("New"),
                             ModeProfile("Wave", style=1, style_exceptions=(("techno", -1.0),))])

    def weights(self, style):
        self.lean.heard = style
        return self.lean.log_weights()

    def test_rock_and_electronic_pull_opposite_ways(self):
        rock, techno = self.weights("rock and roll"), self.weights("techno")
        self.assertGreater(rock["Band"], 0)
        self.assertEqual(rock["Band"], techno["Laser"])
        self.assertEqual(rock["Laser"], techno["Band"])
        self.assertEqual(rock["New"], 0)

    def test_an_exception_replaces_the_lean_for_its_style_only(self):
        self.assertLess(self.weights("techno")["Wave"], 0)
        self.assertGreater(self.weights("electro")["Wave"], 0)

    def test_pop_other_unknown_and_off_change_nothing(self):
        for style in ("pop", "other", "", "something new"):
            self.assertEqual(self.weights(style), {})
            self.assertEqual(self.lean.state, "no_effect")
        self.lean.enabled = False
        self.assertEqual(self.weights("techno"), {})
        self.assertEqual(self.lean.state, "off")

    def test_modes_without_a_lean_change_nothing(self):
        self.lean.set_modes(build_mode_profiles(MODES, global_only=True))
        self.assertEqual(self.weights("techno"), {})

    def test_factors_name_each_mode_once(self):
        self.assertEqual(factors({"Band": 0.0}, ["Band", "Band", "New"]), (("Band", 1.0), ("New", 1.0)))


class TestDraw(unittest.TestCase):
    def test_style_moves_the_draw_and_leaves_no_mode_out(self):
        service = room()
        rock, techno = drawn(service, "rock and roll", 300), drawn(service, "techno", 300)
        self.assertGreater(rock["Layer Cake"], 2 * techno["Layer Cake"])
        self.assertGreater(techno["Metronome"], 2 * rock["Metronome"])
        for shares in (rock, techno):
            self.assertEqual(len(shares), len(MODES["standard_modes"]))

    def test_switched_off_the_draw_is_the_same_as_before(self):
        self.assertEqual(drawn(room(style_choice=False), "techno"), drawn(room(), ""))

    def test_a_change_of_style_never_starts_a_change(self):
        service = room()
        service.set_auto_interval(1000)
        for style in ("rock and roll", "techno", "electro", ""):
            for _ in range(300):
                self.assertIsNone(service.update(1 / 30, MusicSnapshot(style=style, **GROOVE)))

    def test_the_change_at_a_new_song_uses_the_style_known_then(self):
        service = room()
        service.update(1 / 30, MusicSnapshot(style="techno", **GROOVE))
        orders = None
        for i in range(60):
            orders = orders or service.update(1 / 30, MusicSnapshot(style="techno", is_song_change=i == 0, **GROOVE))
        self.assertEqual(orders.reason, "song_change")
        status = service.get_status()
        if service._manager.last_cast_result.wildcard_triggered:
            self.assertEqual(status.last_pick_style, "")
        else:
            self.assertEqual(status.last_pick_style, "techno")
        self.assertEqual({m for m, _ in status.last_pick}, {o.target_mode for o in orders.orders})

    def test_the_switch_and_the_summary(self):
        service = room()
        service.update(1 / 30, MusicSnapshot(style="electro", **GROOVE))
        self.assertEqual(service.get_status().style_summary(), {"heard": "electro", "state": "on", "pickStyle": "", "pick": []})
        service.set_style_choice(False)
        self.assertEqual(service.get_status().style_state, "off")


class TestBridge(unittest.TestCase):
    def test_the_signal_reaches_the_snapshot(self):
        listener = SimpleNamespace(context=SimpleNamespace(), signals=SimpleNamespace(style="techno"))
        self.assertEqual(build_music_snapshot(listener).style, "techno")
        listener.signals.style = None
        self.assertEqual(build_music_snapshot(listener).style, "")

    def test_every_lean_is_in_range(self):
        for mode in build_mode_profiles(MODES):
            for value in (mode.style, *dict(mode.style_exceptions).values()):
                self.assertTrue(-2 <= value <= 2, mode.name)
