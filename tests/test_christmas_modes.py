"""
tests/test_christmas_modes.py - the Christmas modes in the real system, and the panel's CHRISTMAS ONLY button:
while it is on, nothing but a Christmas mode can reach the LEDs, by hand or automatically.
"""
import importlib
import json
import os
import time
import unittest
from unittest.mock import MagicMock, patch

import numpy as np
import pygame

import core.TransitionBridge as TransitionBridge
from core.Mode_master import Mode_master
from hardware.Fake_leds import FakeLedsVisualizer
from hardware.Udp_Sender import Udp_Sender
from modes.Christmas_mode_base import ChristmasMode
from modes.Santa_train_mode import Santa_train_mode
from transitions.api import SegmentOrder, TransitionOrders
from utils.choreography import DRIVERS

CONFIG = os.path.join(os.path.dirname(__file__), "..", "config", "modes.json")
with open(CONFIG, encoding="utf-8") as f:
    GLOBAL_MODES = json.load(f)["global_modes"]
CHRISTMAS = {e["name"]: e for e in GLOBAL_MODES if e.get("theme") == "christmas"}


def make_listener():
    listener = MagicMock()
    listener.luminosite, listener.sensi, listener.dt = 0.8, 0.5, 1 / 30
    listener.signals = None
    listener.band_flux = np.zeros(16)
    listener.beat_count = 0
    for name in ("smoothed_fft_band_values", "asserved_fft_band", "_delayed_asserved_fft_band"):
        setattr(listener, name, np.zeros(16))
    listener.nb_of_fft_band = 16
    for name in ("asserved_total_power", "beat_trust", "beat_confidence", "beat_phase", "rhythm_salience", "bpm"):
        setattr(listener, name, 0.0)
    for name in ("is_song_change", "is_verse_chorus_change", "live_is_song_change", "live_is_verse_chorus_change", "is_beat"):
        setattr(listener, name, False)
    ctx = listener.context
    ctx.energy, ctx.beat_trust, ctx.salience, ctx.tension, ctx.novelty, ctx.power = 0.6, 0.0, 0.0, 0.2, 0.3, 0.5
    ctx.drop_countdown, ctx.scene = 0.0, "GROOVE"
    for name in ("is_silent", "is_drop_impact", "is_drop_imminent", "is_real_beat", "is_locked", "is_rhythmic", "is_syncopated"):
        setattr(ctx, name, False)
    return listener


def make_mode_master():
    infos = {"onRaspberry": False, "HARDWARE_MODE": "simulation", "printCpuFpsInfo": False, "auto_transition_time": 25.0}
    return Mode_master(make_listener(), infos, np.zeros((785, 3), dtype=np.int32), np.zeros((519, 3), dtype=np.int32))


class TestRegistry(unittest.TestCase):
    def test_all_modes_are_registered_and_load_on_every_segment(self):
        self.assertEqual(len(CHRISTMAS), 15)
        mm = make_mode_master()
        for seg in mm.segments_list:
            for name, entry in CHRISTMAS.items():
                mode = seg.modes[name]
                self.assertEqual(type(mode).__name__, entry["class"])
                self.assertTrue(mode.IS_GLOBAL)
                self.assertFalse(type(mode).__dict__.get("ABSTRACT", False))
                self.assertIn(mode.LEAD, DRIVERS)
                self.assertIn(f"lead:{mode.LEAD}", entry["tags"])
                self.assertIn("Lead:", type(mode).__doc__)
        self.assertTrue(ChristmasMode.ABSTRACT)

    def test_no_production_mode_imports_the_lab(self):
        for entry in CHRISTMAS.values():
            module = importlib.import_module(f"modes.{entry['module']}")
            with open(module.__file__, encoding="utf-8") as f:
                self.assertNotIn("research.", f.read())


class TestDrawing(unittest.TestCase):
    def test_every_mode_lights_the_room_and_goes_dark_in_silence(self):
        mm = make_mode_master()
        for name in CHRISTMAS:
            with self.subTest(mode=name):
                mm.listener.context.is_silent = False
                brightest = 0
                for seg in mm.segments_list:
                    seg.execute_mode_swap(name)
                for _ in range(300):
                    for seg in mm.segments_list:
                        seg.modes[name].run()
                    brightest = max(brightest, max(int(s.rgb_list.max()) for s in mm.segments_list))
                self.assertGreater(brightest, 100)
                mm.listener.context.is_silent = True
                for _ in range(150):
                    for seg in mm.segments_list:
                        seg.modes[name].run()
                self.assertLess(max(int(s.rgb_list.max()) for s in mm.segments_list), 6)

    def test_frame_cost(self):
        """AXIOM-01: at most 0.20 ms per segment (best of 5, so another program's load does not count)."""
        mm = make_mode_master()
        for name in CHRISTMAS:
            with self.subTest(mode=name):
                for seg in mm.segments_list:
                    seg.execute_mode_swap(name)
                best = 9e9
                for _ in range(5):
                    t0 = time.perf_counter()
                    for _ in range(30):
                        for seg in mm.segments_list:
                            seg.modes[name].run()
                    best = min(best, (time.perf_counter() - t0) * 1000.0 / 30 / len(mm.segments_list))
                self.assertLessEqual(best, 0.20)

    def test_a_segment_started_late_by_a_transition_joins_the_others(self):
        listener = make_listener()
        modes = [Santa_train_mode("t", "Segment v1", listener, None, list(range(173)), np.zeros((173, 3), dtype=np.int32), {})
                 for _ in range(2)]
        clock = [1000.0]
        with patch("modes.Christmas_mode_base.time.monotonic", side_effect=lambda: clock[0]):
            for m in modes:
                m.start()
            for frame in range(90):
                modes[0].run()
                if frame >= 45:                     # the second one waits 1.5 s before its first frame
                    modes[1].run()
                clock[0] += 1 / 30
        self.assertAlmostEqual(modes[0].t, modes[1].t, delta=0.1)


class TestNewModes(unittest.TestCase):
    def play(self, module, seconds, script=None):
        """Draws the whole room; returns {segment id: (frames, LEDs, 3)} and the modes."""
        mm = make_mode_master()
        mm.listener.beat_count = 0
        name = next(n for n, e in CHRISTMAS.items() if e["module"] == module)
        for seg in mm.segments_list:
            seg.execute_mode_swap(name)
        modes = {s.id: s.modes[name] for s in mm.segments_list}
        shots = {s.id: [] for s in mm.segments_list}
        for i in range(int(seconds * 30)):
            if script is not None:
                script(i, mm.listener)
            for s in mm.segments_list:
                s.modes[name].run()
                shots[s.id].append(s.rgb_list.copy())
        return {k: np.array(v) for k, v in shots.items()}, modes

    def test_stars_take_the_colour_of_the_note(self):
        for lo, hi, want in ((0, 5, (1, 0, 0)), (5, 10, (0, 1, 0)), (11, 16, (1, 1, 1))):
            def note(i, listener):
                listener.band_flux = np.zeros(16)
                if i == 5:
                    listener.band_flux[lo:hi] = 20.0
            shots, _ = self.play("Christmas_stars_mode", 0.5, note)
            frame = np.concatenate([v[5] for v in shots.values()])
            self.assertEqual(int(np.concatenate([v[4] for v in shots.values()]).max()), 0)
            self.assertGreater(int(frame.max()), 150, "the star lights on the frame of the note")
            lit = frame[frame.max(axis=1) > 150]
            self.assertTrue(((lit > 100).astype(int) == want).all())

    def test_trees_rise_with_the_music_and_star_at_the_top(self):
        def song(i, listener):
            listener.context.energy = 0.1 if i < 90 else 0.95
        shots, modes = self.play("Christmas_tree_meter_mode", 5.0, song)
        green = (shots["v2"][:, :, 1] > 100).sum(axis=1)
        self.assertLess(green[80], 100)
        self.assertGreater(green[110], green[80] + 50)
        self.assertGreater(int(shots["v2"][88:130, -5:].min(axis=2).max()), 200, "white star at the top")
        self.assertLess(int(shots["v2"][80, -5:].max()), 10)

    def test_candles_light_from_the_left_and_all_go_out(self):
        shots, modes = self.play("Candles_mode", 22.0)
        flame = {k: (v[:, :, 1] > 60).any(axis=1) for k, v in shots.items()}
        first = {k: int(np.flatnonzero(f)[0]) for k, f in flame.items()}
        self.assertEqual(sorted(first, key=first.get), ["h00", "v1", "h10", "h11", "v2", "h20", "v3", "h31", "h32", "h30", "v4"])
        together = np.all([f for f in flame.values()], axis=0)
        self.assertTrue(together.any(), "all eleven burn at once")
        self.assertFalse(np.any([f[-1] for f in flame.values()]) and together[-1])
        dark_again = ~np.any([f for f in flame.values()], axis=0)
        self.assertTrue(dark_again[int(np.flatnonzero(together)[-1]):].any(), "and they are all blown out")

    def test_there_is_one_red_nose_and_every_segment_agrees_on_it(self):
        shots, modes = self.play("Rudolph_mode", 90.0)
        self.assertEqual(len({(round(m.px, 6), round(m.py, 6)) for m in modes.values()}), 1)
        seen = {k for k, v in shots.items() if (v[:, :, 0] > 200).any()}
        self.assertEqual(seen, set(shots), "he visits the whole room")
        self.assertEqual(max(int(v[:, :, 1:].max()) for v in shots.values()), 0, "red only")
        lit = np.stack([(v[:, :, 0] > 100).sum(axis=1) for v in shots.values()]).sum(axis=0)
        self.assertLess(np.median(lit), 40, "one small light in a dark room")


class TestChristmasOnly(unittest.TestCase):
    def setUp(self):
        self.mm = make_mode_master()

    def shown(self):
        return {s.get_current_mode() for s in self.mm.segments_list}

    def button(self, enabled):
        return self.mm.handle_panel_command({"type": "set_christmas_only", "enabled": enabled})

    def next_targets(self):
        music = TransitionBridge.build_music_snapshot(self.mm.listener)
        self.mm.transitions.request_next()
        for _ in range(900):
            orders = self.mm.transitions.update(1 / 30, music)
            if orders is not None:
                self.mm.transitions.acknowledge(TransitionBridge.apply_orders(self.mm, orders))
                for seg in self.mm.segments_list:
                    if seg.is_in_transition:
                        seg.execute_mode_swap(seg.target_mode_name)
                return {o.target_mode for o in orders.orders}
        self.fail("no transition was ordered")

    def test_on_shows_one_christmas_mode_everywhere_at_once(self):
        self.assertTrue(self.button(True))
        self.assertEqual(len(self.shown()), 1)
        self.assertLessEqual(self.shown(), set(CHRISTMAS))
        self.assertTrue(self.mm._panel_state()["christmas_only"])

    def test_on_keeps_the_christmas_mode_already_showing(self):
        self.mm.handle_panel_command({"type": "set_global_mode", "mode": "Fireplace"})
        self.button(True)
        self.assertEqual(self.shown(), {"Fireplace"})

    def test_a_night_of_automatic_changes_stays_christmas_and_varied(self):
        self.button(True)
        seen = set()
        for _ in range(250):
            targets = self.next_targets()
            self.assertEqual(len(targets), 1, "all segments together")
            seen |= targets
            self.assertLessEqual(self.shown(), set(CHRISTMAS))
        self.assertLessEqual(seen, set(CHRISTMAS))
        self.assertNotIn("Christmas Party", seen, "already a medley: by hand only")
        self.assertEqual(len(seen), 14, f"some modes never came: {set(CHRISTMAS) - seen}")

    def test_a_change_queued_before_the_click_cannot_bring_another_mode(self):
        self.button(True)
        before = self.shown()
        orders = TransitionOrders(orders=tuple(
            SegmentOrder(segment=s.name, target_mode="Bar Clock", technique="fade_in_out", duration=1.0)
            for s in self.mm.segments_list), reason="drop_impact")
        ack = TransitionBridge.apply_orders(self.mm, orders)
        self.assertEqual(ack.accepted, ())
        self.assertFalse(any(s.is_in_transition for s in self.mm.segments_list))
        self.assertEqual(self.shown(), before)

    def test_click_during_a_running_transition(self):
        for seg in self.mm.segments_list:
            seg.change_mode("Bar Clock", {"type": "fade_in_out", "duration": 5.0})
        self.button(True)
        self.assertFalse(any(s.is_in_transition for s in self.mm.segments_list))
        self.assertLessEqual(self.shown(), set(CHRISTMAS))

    def test_hand_picks_of_other_modes_are_refused_while_on(self):
        self.button(True)
        before = self.shown()
        for command in ({"type": "set_global_mode", "mode": "Bar Clock"}, {"type": "set_mode_scope", "scope": "local"},
                        {"type": "set_mode_scope", "scope": "global", "mode": "Bar Clock"},
                        {"type": "set_segment_mode", "segment": "v4", "mode": "Rainbow"}):
            self.assertFalse(self.mm.handle_panel_command(command), command)
        self.assertEqual(self.shown(), before)
        for name in CHRISTMAS:
            self.assertTrue(self.mm.handle_panel_command({"type": "set_global_mode", "mode": name}))
            self.assertEqual(self.shown(), {name})

    def test_off_gives_back_the_scope_from_before(self):
        self.mm.handle_panel_command({"type": "set_mode_scope", "scope": "local"})
        self.button(True)
        self.button(False)
        self.assertFalse(self.shown() & set(CHRISTMAS))
        self.assertFalse(self.mm._use_global_modes)

        self.mm.handle_panel_command({"type": "set_global_mode", "mode": "Bar Clock"})
        self.button(True)
        self.button(False)
        self.assertTrue(self.mm._use_global_modes)
        self.assertTrue(self.mm.handle_panel_command({"type": "set_global_mode", "mode": "Bar Clock"}))

    def test_works_while_held_and_ignores_nonsense(self):
        self.mm.handle_panel_command({"type": "set_locked", "locked": True})
        self.assertTrue(self.button(True))
        self.assertLessEqual(self.shown(), set(CHRISTMAS))
        self.assertTrue(self.mm.transitions.get_status().is_locked)
        for bad in (None, "yes", 1):
            self.assertFalse(self.button(bad))


class TestPanelButton(unittest.TestCase):
    def setUp(self):
        self.vis = FakeLedsVisualizer()
        self.hud = self.vis.hud
        self.hud.christmas_only, self.hud._last_xmas_ts, self.hud.selected_global_idx = False, 0.0, 0
        self.sent = []
        self.vis.set_control_handler(self.sent.append)
        self.vis.segment_modes.clear()
        self.vis.set_hud_only(True)

    def tearDown(self):
        self.hud.christmas_only = False
        self.vis._transition_data = None
        self.vis.set_control_handler(None)
        self.vis.set_hud_only(False)

    def render(self, data):
        self.vis._transition_data = data
        with patch.object(self.vis, "handle_events"):
            self.vis.show()

    def press(self, rect=None, key=None):
        event = (pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center) if rect is not None
                 else pygame.event.Event(pygame.KEYDOWN, key=key))
        return self.hud.handle_event(event, MagicMock(), self.vis.send_control_command)

    def test_click_and_hotkey_toggle(self):
        self.render({})
        self.assertTrue(self.press(self.hud._rect_xmas))
        self.assertEqual(self.sent[-1], {"type": "set_christmas_only", "enabled": True})
        self.assertTrue(self.press(key=pygame.K_c))
        self.assertEqual(self.sent[-1], {"type": "set_christmas_only", "enabled": False})

    def test_button_follows_the_show(self):
        self.render({"christmas_only": True})
        self.assertTrue(self.hud.christmas_only)
        self.render({})
        self.assertFalse(self.hud.christmas_only)

    def test_button_overlaps_nothing_and_fits(self):
        self.render({})
        others = [self.hud._rect_hold, self.hud._rect_scope, self.hud._rect_global_apply, self.hud._rect_global_next]
        self.assertEqual(self.hud._rect_xmas.collidelist(others), -1)
        self.assertLessEqual(self.hud._rect_xmas.right, self.vis._current_window_size[0])
        for label in ("CHRISTMAS ONLY: ON  (C)", "CHRISTMAS ONLY: OFF  (C)"):
            self.assertLess(self.hud._hud_value(label, (255, 255, 255)).get_width(), self.hud._rect_xmas.width)

    def test_footer_hint_stays_inside_the_panel(self):
        for data in ({}, {"christmas_only": True}):
            for scope in (False, True):
                self.render(data)
                self.hud.global_scope = scope
                text, colour = self.hud._draw_scope_rows(self.vis.screen, 0.0)
                self.assertLess(self.hud._hud_value(text, colour).get_width(), 400 - 2 * 14)

    def test_arrows_only_cycle_christmas_modes_while_on(self):
        self.render({"christmas_only": True})
        seen = set()
        for _ in range(len(CHRISTMAS)):
            self.press(self.hud._rect_global_next)
            seen.add(self.sent[-1]["mode"])
        self.assertEqual(seen, set(CHRISTMAS))
        count = len(self.sent)
        self.press(key=pygame.K_g)
        self.hud.mode_catalog = {"v4": ["Rainbow", "Power Bar"]}
        self.hud._cycle_segment_mode("segment_v4", 1, self.sent.append)
        self.assertEqual(len(self.sent), count, "scope and segment arrows must stay quiet")

    def test_the_state_travels_to_the_panel_process(self):
        sender = Udp_Sender("127.0.0.1", 9001, 100)
        sender.sock.close()
        sender.sock = MagicMock()
        sender._transitions = MagicMock()
        sender._transitions.get_status.return_value = MagicMock(
            is_in_transition=False, is_pending=False, progress=0.0, technique=None, is_locked=False)
        sender.set_control_handler(MagicMock(), {}, lambda: {"christmas_only": True})
        sender._send_transition_state()
        self.assertTrue(json.loads(sender.sock.sendto.call_args[0][0])["christmas_only"])
        sender._control_sock and sender._control_sock.close()


if __name__ == "__main__":
    unittest.main()
