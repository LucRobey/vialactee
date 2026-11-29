"""
tests/test_heard.py
utils/heard.py (the heard kick, the kick leaving, no pulse) and the modes that draw with it.
That a mode with an empty record behaves as before is covered by the other mode tests, which feed no signals.
"""
import importlib
import types
import unittest
from unittest.mock import MagicMock

import numpy as np

import modes.Mode as BaseModeMod
from tools.choreography_matrix import SyntheticListener, step_synthetic_music
from utils.heard import PUNCH_GAP_S, Heard

FPS = 60

KICK_LED = ("Middle_bar_mode", "Power_bar_mode", "Impact_shockwave_mode", "Hyper_strobe_mode",
            "Extending_waves_mode", "Chromatic_chaser_mode", "Horizon_scanning_blade_mode")
CLOCK_LED = ("Tableaux_mode", "Flip_flop_mode", "Bar_clock_mode", "Construction_mode", "Mosaic_mode",
             "Negative_space_mode")


def record(kick=0.0, kick_present=True, no_beat=False):
    return types.SimpleNamespace(kick=kick, kick_present=kick_present, no_beat=no_beat)


def mode_class(name):
    return getattr(importlib.import_module(f"modes.{name}"), name)


def play(name, signals_at, frames=600, segment="v2", n=173):
    """Draw `frames` frames of the synthetic clip; `signals_at(frame)` fills listener.signals."""
    listener = SyntheticListener()
    modifiers = np.array([1.0, 1.0, 1.0, 0.0], dtype=np.float32)
    rgb = np.zeros((n, 3), dtype=np.int32)
    mode = mode_class(name)(name, segment, listener, None, list(range(n)), rgb, {})
    mode.start()
    out = np.zeros((frames, n, 3), dtype=np.int32)
    for f in range(frames):
        step_synthetic_music(listener, f, modifiers)
        listener.signals = signals_at(f)
        mode.run()
        out[f] = rgb
    return out, mode


class TestHeard(unittest.TestCase):
    def setUp(self):
        self.listener = types.SimpleNamespace(signals=None, context=None, dt=1.0 / FPS)
        self.mode = BaseModeMod.Mode("t", "v2", self.listener, None, [0], np.zeros((1, 3), dtype=np.int32), {})
        self.heard = Heard(self.mode)

    def step(self, signals, frames=1):
        self.listener.signals = signals
        for _ in range(frames):
            self.heard.update()

    def test_an_empty_or_made_up_record_changes_nothing(self):
        for signals in (None, record(kick=None, kick_present=None, no_beat=None), MagicMock()):
            self.step(signals, 5)
            self.assertFalse(self.heard.knows or self.heard.hit or self.heard.drumless or self.heard.no_beat)
            self.assertEqual((self.heard.env, self.heard.here, self.heard.beat), (0.0, 1.0, 1.0))
            self.assertEqual(self.heard.pulse(0.37), 0.37)

    def test_a_kick_punches_at_once_and_not_twice_within_the_gap(self):
        self.step(record(kick=1.0))
        self.assertTrue(self.heard.hit)
        self.assertEqual(self.heard.env, 1.0)
        self.assertEqual(self.heard.pulse(0.0), 1.0)
        self.step(record(kick=1.0))
        self.assertFalse(self.heard.hit)
        self.step(record(), int(PUNCH_GAP_S * FPS))
        self.assertLess(self.heard.env, 0.1)
        self.step(record(kick=0.6))
        self.assertTrue(self.heard.hit)

    def test_without_a_beat_the_pump_does_not_depend_on_the_tracker(self):
        self.step(record(kick_present=False, no_beat=True), 3 * FPS)
        self.assertAlmostEqual(self.heard.pulse(0.0), self.heard.pulse(1.0), places=3)

    def test_a_state_that_flickers_does_not_make_the_light_jump(self):
        self.step(record(kick_present=False, no_beat=True), 3 * FPS)
        before = (self.heard.here, self.heard.beat)
        self.step(record())
        self.assertLess(self.heard.here - before[0], 0.1)
        self.assertLess(self.heard.beat - before[1], 0.1)

    def test_a_break_keeps_a_softer_pump_and_a_kick_ends_it_at_once(self):
        self.step(record(kick_present=False), 3 * FPS)
        self.assertTrue(self.heard.drumless)
        self.assertTrue(0.2 < self.heard.pulse(1.0) < 0.6)
        self.step(record(kick=1.0))
        self.assertFalse(self.heard.drumless)
        self.assertEqual(self.heard.here, 1.0)

    def test_between_two_kicks_the_tracker_adds_nothing(self):
        self.step(record(kick=1.0))
        self.step(record(), FPS)
        self.assertLess(self.heard.pulse(1.0), 0.01)


class TestModesThatListen(unittest.TestCase):
    def tearDown(self):
        BaseModeMod.Mode.reset_mood_colors()

    def test_the_heard_kick_changes_the_picture(self):
        for name in KICK_LED:
            with self.subTest(mode=name):
                quiet, _ = play(name, lambda f: record())
                kicked, _ = play(name, lambda f: record(kick=1.0 if f % 28 == 0 else 0.0))
                self.assertGreater(int(np.abs(kicked - quiet).max()), 20)
                self.assertGreater(int(kicked.max()), 0)

    def test_every_adapted_mode_draws_through_a_break_and_without_a_beat(self):
        def signals(f):
            part = (f // 200) % 3          # kick here, kick away, no beat
            return record(kick=1.0 if part == 0 and f % 28 == 0 else 0.0, kick_present=part == 0, no_beat=part == 2)

        lit_from_start = tuple(n for n in CLOCK_LED if n != "Mosaic_mode")   # Mosaic fills one segment per step
        for name in KICK_LED + lit_from_start + ("Metronome_mode",):
            with self.subTest(mode=name):
                frames, _ = play(name, signals, frames=900)
                self.assertGreater(int(frames[200:600].max()), 0, "never dark through the break and the no-beat part")

    def test_cast_clocks_slow_down_without_a_beat(self):
        for name in CLOCK_LED:
            with self.subTest(mode=name):
                steps = {}
                for label, present, no_beat in (("kick", True, False), ("break", False, False), ("no beat", False, True)):
                    _, mode = play(name, lambda f: record(kick_present=present, no_beat=no_beat), frames=1200)
                    steps[label] = mode.clock.step
                self.assertLess(steps["no beat"], steps["kick"])
                self.assertEqual(steps["break"], steps["kick"], "the beat goes on without the kick")

    def test_flashing_modes_keep_their_distance_on_made_up_fast_kicks(self):
        fast = lambda f: record(kick=1.0 if f % 6 == 0 else 0.0)        # ten kicks a second
        for name in ("Hyper_strobe_mode", "Impact_shockwave_mode"):
            with self.subTest(mode=name):
                punches = []
                _, mode = play(name, fast, frames=1)
                modifiers = np.array([1.0, 1.0, 1.0, 0.0], dtype=np.float32)
                for f in range(1, 600):
                    step_synthetic_music(mode.listener, f, modifiers)
                    mode.listener.signals = fast(f)
                    mode.run()
                    if mode.heard.hit:
                        punches.append(f)
                gaps = np.diff(punches) / FPS
                self.assertGreaterEqual(float(gaps.min()), PUNCH_GAP_S - 1e-9)


if __name__ == "__main__":
    unittest.main()
