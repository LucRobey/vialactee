"""
tests/test_storage_places.py - Storage Places and AUTO layers, on the real Mode_master and segments.

The two checks agreed with the owner:
1. One hour of replay on a place that allows 4 effects never shows a fifth.
2. A layer with a named effect never changes over 200 draws.
"""
import asyncio
import random
import unittest
from unittest.mock import MagicMock

import numpy as np

import core.PanelCommands as PanelCommands
import core.StoragePlaces as StoragePlaces
import core.TransitionBridge as TransitionBridge
from core.EffectGuard import OFF
from core.Mode_master import Mode_master
from core.StoragePlaces import AUTO, FREE, Layer, PlaceError, StoragePlace
from transitions.api import LayerSpec, MusicSnapshot, PolicyError

FOUR = ("Rainbow", "Shining Stars", "Middle Bar", "Extending Waves")
PILLARS = {"v1", "v2", "v3", "v4"}
FPS = 10  # transitions last 0.4 s or more: ten looks a second miss nothing and keep the hour short


def _still(*_args, **_kwargs):
    """Stands in for the drawing code: these tests check which effect plays, not its pixels."""


def make_mode_master():
    listener = MagicMock()
    listener.luminosite = 0.8
    listener.sensi = 0.5
    listener.context = None
    for name in ("smoothed_fft_band_values", "asserved_fft_band", "_delayed_asserved_fft_band"):
        setattr(listener, name, np.zeros(16))
    listener.nb_of_fft_band = 16
    listener.asserved_total_power = 0.0
    infos = {"onRaspberry": False, "HARDWARE_MODE": "simulation", "printCpuFpsInfo": False,
             "hardware_profile": "full", "auto_transition_time": 20.0}
    mm = Mode_master(listener, infos, np.zeros((785, 3), dtype=np.int32), np.zeros((519, 3), dtype=np.int32))
    for deck in mm.decks:
        for seg in deck.segments_list:
            for mode in seg.modes.values():
                mode.update = mode.render = _still
    return mm


def show(seed):
    """Endless made-up show, one MusicSnapshot per frame: beats, drops, verse and song changes."""
    rng = random.Random(seed)
    dt, t = 1.0 / FPS, 0.0
    next_drop, next_verse, next_song = 45.0, 30.0, 210.0
    level = {k: 0.5 for k in ("energy", "salience", "novelty", "tension")}
    while True:
        t += dt
        phase = (t * 2.0) % 1.0
        drop = verse = song = False
        if t >= next_drop:
            drop, next_drop = True, t + rng.uniform(5.0, 90.0)
        if t >= next_verse:
            verse, next_verse = True, t + rng.uniform(10.0, 45.0)
            level = {k: rng.random() for k in level}
        if t >= next_song:
            song, next_song = True, t + rng.uniform(120.0, 300.0)
        yield MusicSnapshot(beat_phase=phase, is_beat=phase < 2.0 * dt, beat_trust=0.8, is_drop_impact=drop,
                            is_verse_chorus_change=verse, is_song_change=song, lookahead_seconds=0.0, **level)


def frame(mm, music, dt=1.0 / FPS):
    """One pass of Mode_master.update() without audio, hardware or pixels. Returns the orders, if any."""
    status = mm.transitions.get_status()
    for seg in mm.segments_list:
        seg.update(status, _still, dt=dt)
    orders = mm.transitions.update(dt, music)
    if orders is not None:
        mm.transitions.acknowledge(TransitionBridge.apply_orders(mm, orders))
    mm.decks._move_on(dt)       # the crossfader, when a scene comes in with a fade
    return orders


def on_stage(mm, ids=None):
    """Every effect visible right now, incoming ones included."""
    return {m for s in mm.segments_list if ids is None or s.id in ids
            for m in (s.activ_mode, s.target_mode_name) if m}


def settle(mm, music, seconds=12.0):
    for _ in range(int(seconds * FPS)):
        frame(mm, next(music))


class StoragePlaceCase(unittest.TestCase):
    def setUp(self):
        random.seed(20261222)
        self.mm = make_mode_master()

    def start(self, *layers, name="Test"):
        self.mm._storage_places = {FREE.name: FREE, name: StoragePlace(name, tuple(layers))}
        reason = PanelCommands.start_storage_place(self.mm, name)
        self.assertEqual(reason, "")


class TestAgreedChecks(StoragePlaceCase):
    def test_one_hour_on_four_allowed_effects_never_shows_a_fifth(self):
        self.start(Layer("all", AUTO, FOUR))
        music = show(seed=1)
        settle(self.mm, music)
        seen, orders = set(), 0
        for _ in range(3600 * FPS):
            orders += frame(self.mm, next(music)) is not None
            stage = on_stage(self.mm)
            if not stage <= set(FOUR):
                self.fail(f"not allowed here: {stage - set(FOUR)}")
            seen |= stage
        self.assertEqual(seen, set(FOUR), "every allowed effect should have had its turn")
        self.assertGreater(orders, 100, "the hour must contain real changes, or it proves nothing")

    def test_a_named_effect_never_changes_over_200_draws(self):
        self.start(Layer("pillars", "Metronome"), Layer("horizontals", AUTO, FOUR))
        music = show(seed=2)
        settle(self.mm, music)
        draws, others = 0, set()
        while draws < 200:
            self.mm.transitions.request_next()
            orders = None
            for _ in range(20 * FPS):
                orders = frame(self.mm, next(music)) or orders
                self.assertEqual(on_stage(self.mm, PILLARS), {"Metronome"})
                if orders is not None and not self.mm.transitions.get_status().is_in_transition:
                    break
            self.assertIsNotNone(orders, "a draw was asked for and nothing came")
            self.assertFalse(PILLARS & {o.segment.replace("Segment ", "") for o in orders.orders})
            others.add(tuple(s.activ_mode for s in self.mm.segments_list if s.id not in PILLARS))
            draws += 1
        self.assertGreater(len(others), 10, "the AUTO layer must keep changing meanwhile")


class TestStarting(StoragePlaceCase):
    def test_pressing_a_place_at_any_moment_leaves_only_its_effects(self):
        music = show(seed=3)
        rng = random.Random(3)
        pool = sorted(m for m in self.mm.segments_list[0].modes if m != OFF and not self.mm.segments_list[0].modes[m].IS_GLOBAL)
        for _ in range(60):
            for _ in range(rng.randrange(1, 15 * FPS)):
                frame(self.mm, next(music))
            allowed = tuple(rng.sample(pool, 4))
            self.start(Layer("pillars", allowed[0]), Layer("horizontals", AUTO, allowed[1:]))
            settle(self.mm, music, 9.0)
            self.assertEqual(on_stage(self.mm, PILLARS), {allowed[0]})
            self.assertLessEqual(on_stage(self.mm), set(allowed))

    def test_a_place_starts_while_changes_are_held(self):
        self.mm.transitions.set_locked(True)
        self.start(Layer("all", "Rainbow"))
        settle(self.mm, (MusicSnapshot() for _ in iter(int, 1)), 6.0)
        self.assertEqual(on_stage(self.mm), {"Rainbow"})

    def test_an_effect_picked_by_hand_on_a_named_layer_goes_back_at_the_next_draw(self):
        self.start(Layer("pillars", "Metronome"), Layer("horizontals", AUTO, FOUR))
        music = show(seed=4)
        settle(self.mm, music)
        self.assertTrue(PanelCommands.select_segment_mode(self.mm, "v1", "Power Bar"))
        self.assertEqual(on_stage(self.mm, {"v1"}), {"Power Bar"})
        self.mm.transitions.request_next()
        settle(self.mm, music)
        self.assertEqual(on_stage(self.mm, PILLARS), {"Metronome"})

    def test_room_effects_and_back(self):
        music = show(seed=5)
        self.start(Layer("all", AUTO, ("Bar Clock", "Mosaic")))
        settle(self.mm, music)
        for _ in range(300 * FPS):
            frame(self.mm, next(music))
            self.assertLessEqual(on_stage(self.mm), {"Bar Clock", "Mosaic"})
        self.start(Layer("all", "Tableaux"))
        settle(self.mm, music, 60.0)
        self.assertEqual(on_stage(self.mm), {"Tableaux"})
        self.assertEqual(PanelCommands.start_storage_place(self.mm, FREE.name), "")
        settle(self.mm, music)
        self.assertFalse(any(self.mm.segments_list[0].modes[m].IS_GLOBAL for m in on_stage(self.mm)))

    def test_the_test_day_leaves_out_the_effects_that_the_flash_limit_darkens_most(self):
        left_out = {"Spectral Avalanche", "Concentric Radial Ripple", "Extending Waves", "Shining Stars"}
        names = ("Test Day", "Test Day Room")
        allowed = {name: set(self.mm._storage_places[name].layers[0].allowed) for name in names}
        self.assertEqual(set.union(*allowed.values()), set(self.mm.segments_list[0].modes) - left_out - {OFF})
        music = show(seed=6)
        for name in names:
            self.assertEqual(PanelCommands.start_storage_place(self.mm, name), "")
            settle(self.mm, music, 60.0)
            for _ in range(600 * FPS):
                frame(self.mm, next(music))
                self.assertLessEqual(on_stage(self.mm), allowed[name])

    def test_changing_the_scope_by_hand_leaves_the_place(self):
        self.start(Layer("all", AUTO, FOUR))
        self.assertTrue(self.mm.handle_panel_command({"type": "set_global_mode", "mode": "Mosaic"}))
        self.assertEqual(self.mm.get_state_snapshot()["storagePlace"], "")
        self.assertTrue(self.mm.handle_panel_command({"type": "set_mode_scope", "scope": "local"}))
        self.assertEqual(self.mm.get_state_snapshot()["storagePlace"], FREE.name)

    def test_commands_and_snapshot(self):
        names = self.mm.get_state_snapshot()["storagePlaces"]
        self.assertEqual(names[0], FREE.name)
        self.assertGreater(len(names), 1)
        for name in names:  # every place shipped in config/storage_places.json must start
            self.assertTrue(self.mm.handle_panel_command({"type": "start_storage_place", "name": name}), name)
            self.assertEqual(self.mm.get_state_snapshot()["storagePlace"], name)
        ask = {"page": "live_deck", "action": "start_storage_place", "payload": {"name": names[1]}}
        self.assertTrue(asyncio.run(self.mm.process_instruction(ask))["applied"])
        ask["payload"] = {"name": "No such place"}
        self.assertFalse(asyncio.run(self.mm.process_instruction(ask))["applied"])
        self.assertEqual(self.mm.get_state_snapshot()["storagePlace"], names[1])


class TestRefused(StoragePlaceCase):
    def refused(self, *layers):
        self.mm._storage_places["Bad"] = StoragePlace("Bad", tuple(layers))
        reason = PanelCommands.start_storage_place(self.mm, "Bad")
        self.assertNotEqual(reason, "")
        self.assertEqual(self.mm.get_state_snapshot()["storagePlace"], FREE.name)
        return reason

    def test_places_that_cannot_play_are_refused_with_a_reason(self):
        self.assertIn("nowhere", self.refused(Layer("nowhere")))
        self.assertIn("No Effect", self.refused(Layer("all", "No Effect")))
        self.assertIn("No Effect", self.refused(Layer("all", AUTO, ("Rainbow", "No Effect"))))
        self.assertIn("v1", self.refused(Layer("horizontals")))                          # pillars left out
        self.assertIn("v1", self.refused(Layer("all"), Layer("v1", "Rainbow")))          # v1 twice
        self.assertIn("Mosaic", self.refused(Layer("pillars", "Mosaic"), Layer("horizontals")))
        self.assertIn("Mosaic", self.refused(Layer("all", AUTO, ("Rainbow", "Mosaic"))))

    def test_a_refusal_keeps_the_place_that_was_playing(self):
        self.start(Layer("all", AUTO, FOUR), name="Good")
        self.mm._storage_places["Bad"] = StoragePlace("Bad", (Layer("nowhere"),))
        self.assertNotEqual(PanelCommands.start_storage_place(self.mm, "Bad"), "")
        music = show(seed=6)
        settle(self.mm, music)
        for _ in range(120 * FPS):
            frame(self.mm, next(music))
            self.assertLessEqual(on_stage(self.mm), set(FOUR))
        self.assertEqual(self.mm.get_state_snapshot()["storagePlace"], "Good")

    def test_unreadable_files_leave_the_free_place(self):
        for raw in (None, [], {"places": 3}, {"places": [{"name": ""}]}, {"places": [{"name": "A", "layers": []}]},
                    {"places": [{"name": "A", "layers": [{"group": "all", "effect": "Rainbow", "allowed": ["Mosaic"]}]}]},
                    {"places": [{"name": "Free", "layers": [{"group": "all"}]}]}):
            with self.assertRaises(PlaceError):
                StoragePlaces.parse_places(raw)
        self.assertEqual(list(StoragePlaces.load_places("no_such_file.json")), [FREE.name])


class TestLayersInTheCaster(StoragePlaceCase):
    """Rules of the draw itself, through the sector's front door."""

    def ids(self, vertical):
        return tuple(s.id for s in self.mm.segments_list if (s.id in PILLARS) == vertical)

    def draw_many(self, n=300):
        manager = self.mm.transitions._manager
        rng = random.Random(9)
        for _ in range(n):
            dna = {k: rng.random() for k in ("energy", "punch", "rhythm", "complexity")}
            manager.allocate_all_segments(dna)
            result = manager.last_cast_result
            manager.memory.record(result.full_cast_by_id, result.groupings_by_zone)
            for sid, mode in result.full_cast_by_id.items():
                manager.set_active_mode(f"Segment {sid}", mode)
            yield result

    def configure(self, **settings):
        from config.coherence_loader import load_coherence_config
        policy = load_coherence_config(self.mm.infos)
        policy["rules"] = settings.pop("rules", policy["rules"])
        policy["settings"].update(settings)
        self.mm.transitions.configure(policy)

    def test_named_effects_do_not_use_up_the_number_of_different_effects(self):
        self.configure(maxDifferentModes=1)
        self.mm.transitions.set_layers((LayerSpec(self.ids(True), "Metronome"), LayerSpec(self.ids(False), "", FOUR)))
        seen = set()
        for r in self.draw_many():
            free = {r.full_cast_by_id[s] for s in self.ids(False)}
            self.assertEqual(len(free), 1)
            seen |= free
        self.assertEqual(seen, set(FOUR))

    def test_layers_with_nothing_in_common_all_keep_changing(self):
        self.configure(maxDifferentModes=1)
        halves = (("v1", "v2"), ("Rainbow", "Metronome")), (("v3", "v4"), ("Power Bar", "Middle Bar"))
        rest = LayerSpec(self.ids(False), "", FOUR[1:])
        self.mm.transitions.set_layers((*(LayerSpec(ids, "", allowed) for ids, allowed in halves), rest))
        seen, stuck = {ids: set() for ids, _ in halves}, 0
        for r in self.draw_many():
            stuck += bool(r.fallback_segments)
            for ids, allowed in halves:
                now = {r.full_cast_by_id[s] for s in ids}
                self.assertLessEqual(now, set(allowed))
                seen[ids] |= now
        for ids, allowed in halves:
            self.assertEqual(seen[ids], set(allowed))
        self.assertLess(stuck, 30, "three separate lists must fit in the limit in nearly every draw")

    def test_a_draw_waiting_for_the_beat_is_dropped_when_the_layers_change(self):
        self.mm.transitions.request_next()
        every = self.ids(True) + self.ids(False)
        self.mm.transitions.set_layers((LayerSpec(every, "", FOUR),), start=False)
        self.assertFalse(self.mm.transitions.get_status().is_pending)
        for _ in range(3 * FPS):
            self.assertIsNone(frame(self.mm, MusicSnapshot(is_beat=True)))

    def test_forbid_rules(self):
        never = {"id": "never", "effect": "forbid", "when": [{"mode": "Hyper Strobe"}, {"mode": "Metronome"}]}
        self.configure(rules=[never])
        # The rule still steers the AUTO layer...
        self.mm.transitions.set_layers((LayerSpec(self.ids(True), "Metronome"),
                                        LayerSpec(self.ids(False), "", ("Hyper Strobe", "Rainbow"))))
        for r in self.draw_many(100):
            self.assertEqual({r.full_cast_by_id[s] for s in self.ids(False)}, {"Rainbow"})
        # ...a list the rule leaves empty is still obeyed: the person's list wins over the rule...
        self.mm.transitions.set_layers((LayerSpec(self.ids(True), "Metronome"),
                                        LayerSpec(self.ids(False), "", ("Hyper Strobe",))))
        for r in self.draw_many(20):
            self.assertEqual({r.full_cast_by_id[s] for s in self.ids(False)}, {"Hyper Strobe"})
        # ...and two named effects that break it do not freeze the third layer.
        self.mm.transitions.set_layers((LayerSpec(("v1", "v2"), "Metronome"), LayerSpec(("v3", "v4"), "Hyper Strobe"),
                                        LayerSpec(self.ids(False), "", FOUR)))
        self.assertGreater(len({r.full_cast_by_id["h00"] for r in self.draw_many(100)}), 2)

    def test_the_sector_refuses_bad_layers_and_keeps_the_old_ones(self):
        good = (LayerSpec(self.ids(True) + self.ids(False), "", FOUR),)
        self.mm.transitions.set_layers(good)
        every = self.ids(True) + self.ids(False)
        for bad in ((LayerSpec(("zz",)),), (LayerSpec(self.ids(True)),), (LayerSpec(every), LayerSpec(("v1",))),
                    (LayerSpec(every, "No Effect"),), (LayerSpec(every, "", ("No Effect",)),)):
            with self.assertRaises(PolicyError):
                self.mm.transitions.set_layers(bad)
        for r in self.draw_many(50):
            self.assertLessEqual(set(r.full_cast_by_id.values()), set(FOUR))


if __name__ == "__main__":
    unittest.main()
