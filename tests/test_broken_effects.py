"""
tests/test_broken_effects.py - A broken effect cannot stop the show, on the real Mode_master and segments.

The check agreed with the owner: break an effect in 4 ways (an error, an impossible number, a number too
big, a wrong size). The other strips continue, and the safe effect replaces the broken one.
"""
import asyncio
import logging
import random
import types
import unittest
from unittest import mock

import numpy as np

import core.Mode_master as Mode_master
import core.PanelCommands as PanelCommands
import Main
from core.EffectGuard import SAFE_LIGHT, StepGuard
from core.StoragePlaces import AUTO, FREE, Layer, StoragePlace
from modes.Mode import Mode
from music.api import Listener

DT = 1.0 / 30.0
VICTIM = "Power Bar"
HEALTHY = "Rainbow"
FOUR = ("Rainbow", "Shining Stars", "Middle Bar", "Extending Waves")


def _error(mode):
    raise RuntimeError("broken on purpose")


def _impossible_number(mode):
    mode.rgb_list[:] = np.full(mode.rgb_list.shape, np.nan)


def _too_big(mode):
    mode.rgb_list[:] = 300


def _wrong_size(mode):
    mode.rgb_list[:] = np.zeros((mode.nb_of_leds + 1, 3))


def _own_list(mode):
    mode.rgb_list = np.zeros((mode.nb_of_leds - 1, 3), dtype=np.int32)


FOUR_WAYS = {"an error": _error, "an impossible number": _impossible_number, "a number too big": _too_big,
             "a wrong size": _wrong_size}
MORE_WAYS = {"infinity": lambda m: m.rgb_list.__setitem__(slice(None), np.full(m.rgb_list.shape, np.inf)),
             "NaN hidden in a blend": lambda m: m.smooth_vectorized(float("nan"), m.mood_colors[0]),
             "a negative number": lambda m: m.rgb_list.__setitem__(slice(None), -5),
             "a list of its own": _own_list}


class Clock:
    """Stands in for the time module inside core/Mode_master.py: one frame is exactly 1/30 s."""

    def __init__(self):
        self.now = 1000.0

    def monotonic(self):
        return self.now

    time = perf_counter = monotonic


class ShowCase(unittest.TestCase):
    def setUp(self):
        random.seed(20261224)
        self.clock = Clock()
        patcher = mock.patch.object(Mode_master, "time", self.clock)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(Mode.reset_mood_colors)
        # One loop per test, as in the show. One per frame used up the local ports of Windows.
        self.loop = asyncio.new_event_loop()
        self.addCleanup(self.loop.close)
        logging.getLogger("EffectGuard").disabled = True
        self.addCleanup(setattr, logging.getLogger("EffectGuard"), "disabled", False)
        listener = Listener({"useMicrophone": False})
        listener.luminosite = 1.0
        # One byte per colour, like the real light outputs: this is where 300 would become 44.
        self.leds = [np.zeros((785, 3), dtype=np.uint8), np.zeros((519, 3), dtype=np.uint8)]
        infos = {"hardware_profile": "full", "HARDWARE_MODE": "simulation", "useMicrophone": False,
                 "auto_transition_time": 20.0}
        self.mm = Mode_master.Mode_master(listener, infos, *self.leds)
        self.mm.leds_list = []  # nothing to show on; the segments still write into self.leds
        self.mm.transitions.set_locked(True)
        self.v1 = self.mm._find_segment_by_name("v1")
        self.count = 0
        for seg in self.mm.segments_list:
            seg.change_way("UP")
            for mode in seg.modes.values():
                mode.run = types.MethodType(self.moving_picture, mode)
            seg.execute_mode_swap(HEALTHY)

    def moving_picture(self, mode):
        """A healthy effect whose every frame is known in advance."""
        mode.rgb_list[:] = self.count % 200 + 20

    def frame(self, times=1):
        for _ in range(times):
            self.count += 1
            self.clock.now += DT
            self.loop.run_until_complete(self.mm.update())

    def break_effect(self, name, way, segments=None):
        for seg in segments or self.mm.segments_list:
            seg.modes[name].run = types.MethodType(way, seg.modes[name])

    def light(self, seg):
        return np.asarray(seg.leds)[seg.indexes].astype(int)

    def assert_others_continue(self):
        for seg in self.mm.segments_list:
            if seg is not self.v1:
                self.assertTrue(np.all(self.light(seg) == self.count % 200 + 20), f"{seg.name} missed a frame")

    def assert_safe_light(self, seg):
        self.assertEqual(seg.activ_mode, SAFE_LIGHT)
        self.assertFalse(seg.is_in_transition)
        goal = Mode._mood_colors[0] * 0.35
        self.assertLessEqual(np.abs(self.light(seg) - goal).max(), 3, "the safe light should have settled")


class TestAgreedCheck(ShowCase):
    def test_four_ways_to_break_an_effect(self):
        for title, way in {**FOUR_WAYS, **MORE_WAYS}.items():
            with self.subTest(title):
                self.setUp()
                self.v1.execute_mode_swap(VICTIM)
                self.frame(5)
                before = self.light(self.v1)
                self.break_effect(VICTIM, way)
                self.frame()
                self.assertEqual(self.v1.activ_mode, SAFE_LIGHT, "replaced on the very frame it broke")
                self.assertLessEqual(np.abs(self.light(self.v1) - before).max(), 26, "no jump, no black frame")
                self.assert_others_continue()
                for _ in range(90):
                    self.frame()
                    self.assert_others_continue()
                self.assert_safe_light(self.v1)
                self.assertEqual(list(self.mm.get_state_snapshot()["brokenEffects"]), [VICTIM])
                self.assertNotIn(VICTIM, self.mm.get_state_snapshot()["availableModes"])
                self.assertNotIn(SAFE_LIGHT, self.mm.get_state_snapshot()["availableModes"])

    def test_every_strip_breaking_on_the_same_frame(self):
        self.frame(3)
        self.break_effect(HEALTHY, _error)
        self.frame(90)
        for seg in self.mm.segments_list:
            self.assert_safe_light(seg)

    def test_a_room_effect_that_breaks_on_one_strip(self):
        self.mm.handle_panel_command({"type": "set_global_mode", "mode": "Mosaic"})
        self.break_effect("Mosaic", _error, [self.v1])
        self.frame(90)
        self.assert_safe_light(self.v1)
        self.assert_others_continue()


class TestDuringATransition(ShowCase):
    def start_transition(self):
        self.v1.execute_mode_swap(HEALTHY)
        self.v1.change_mode(VICTIM, {"type": "fade_in_out", "duration": 1.0})
        self.frame(10)
        self.assertTrue(self.v1.is_in_transition)

    def test_the_incoming_effect_breaks(self):
        for title, way in {**FOUR_WAYS, **MORE_WAYS}.items():
            with self.subTest(title):
                self.setUp()
                self.start_transition()
                self.break_effect(VICTIM, way)
                self.frame()
                self.assertEqual((self.v1.activ_mode, self.v1.target_mode_name), (HEALTHY, SAFE_LIGHT))
                self.frame(90)
                self.assert_safe_light(self.v1)
                self.assert_others_continue()

    def test_the_outgoing_effect_breaks(self):
        for title, way in {**FOUR_WAYS, **MORE_WAYS}.items():
            with self.subTest(title):
                self.setUp()
                self.start_transition()
                self.break_effect(HEALTHY, way, [self.v1])
                self.frame()
                self.assertEqual((self.v1.activ_mode, self.v1.target_mode_name), (SAFE_LIGHT, VICTIM))
                self.frame(40)
                self.assertEqual((self.v1.activ_mode, self.v1.is_in_transition), (VICTIM, False))
                self.assertTrue(np.all(self.light(self.v1) == self.count % 200 + 20))

    def test_both_effects_break(self):
        self.start_transition()
        self.break_effect(HEALTHY, _error, [self.v1])
        self.break_effect(VICTIM, _error)
        self.frame(90)
        self.assert_safe_light(self.v1)

    def test_the_transition_itself_fails(self):
        self.start_transition()
        with mock.patch.object(self.mm.transitions, "blend", side_effect=ValueError("no blend")):
            self.frame()
        self.assertFalse(self.v1.is_in_transition)
        self.assertEqual(self.mm.broken_effects.reasons, {}, "no effect is to blame")
        self.frame()
        self.assertTrue(np.all(self.light(self.v1) == self.count % 200 + 20))
        self.assert_others_continue()

    def test_a_blend_that_overshoots_shows_as_full_light(self):
        self.v1.rgb_list[:] = 300
        self.v1.update_leds()
        self.assertTrue(np.all(self.light(self.v1) == 255), "one byte per colour turns 300 into 44")

    def test_an_effect_that_fails_when_started_stopped_or_warned(self):
        for method in ("start", "terminate", "on_transition_enter", "on_transition_exit", "on_transition_reset"):
            for name in (HEALTHY, VICTIM):
                with self.subTest(method=method, name=name):
                    self.setUp()
                    mode = self.v1.modes[name]
                    setattr(mode, method, mock.Mock(side_effect=RuntimeError(method)))
                    self.v1.change_mode(VICTIM, {"type": "fade_in_out", "duration": 0.5})
                    self.frame(60)
                    self.v1.execute_mode_swap("Middle Bar")
                    self.v1.execute_mode_swap(name)
                    self.frame(60)
                    self.assertIn(self.v1.activ_mode, (name, SAFE_LIGHT))
                    self.assertFalse(self.v1.is_in_transition)
                    self.assert_others_continue()


class TestLeftOut(ShowCase):
    """A broken effect is not drawn again."""

    def play_place(self, *layers):
        self.mm._storage_places = {FREE.name: FREE, "Test": StoragePlace("Test", tuple(layers))}
        return PanelCommands.start_storage_place(self.mm, "Test")

    def drawn(self, changes=25):
        """Ask for changes, and return {segment id: every effect seen on it once they are done}."""
        self.mm.transitions.set_locked(False)
        seen = {seg.id: set() for seg in self.mm.segments_list}
        for _ in range(changes):
            self.mm.transitions.request_next()
            for _ in range(40):
                self.clock.now += DT * 3
                self.count += 1
                self.loop.run_until_complete(self.mm.update())
            for seg in self.mm.segments_list:
                seen[seg.id].add(seg.target_mode_name or seg.activ_mode)
        return seen

    def test_the_free_place_never_draws_it_again(self):
        self.break_effect(HEALTHY, _error)
        self.frame(3)
        self.assertFalse(self.mm.broken_effects.changed, "the transition sector was told")
        seen = self.drawn()
        for sid, names in seen.items():
            self.assertGreater(len(names - {SAFE_LIGHT}), 1, f"{sid} must get other effects again")
        self.assertEqual(self.mm.broken_effects.reasons.keys(), {HEALTHY})
        self.assertNotIn(SAFE_LIGHT, {s.activ_mode for s in self.mm.segments_list})

    def test_a_list_goes_on_with_what_is_left(self):
        self.assertEqual(self.play_place(Layer("all", AUTO, FOUR)), "")
        self.drawn(2)
        self.break_effect("Middle Bar", _error)
        self.drawn(12)
        self.assertEqual(self.mm.broken_effects.reasons.keys(), {"Middle Bar"})
        self.assertEqual(set.union(*self.drawn(12).values()), set(FOUR) - {"Middle Bar"})

    def test_a_named_effect_that_broke_leaves_the_safe_light_on_its_layer_only(self):
        self.assertEqual(self.play_place(Layer("pillars", "Metronome"), Layer("horizontals", AUTO, FOUR)), "")
        self.drawn(2)
        self.break_effect("Metronome", _error)
        self.frame(200)
        for sid, names in self.drawn(12).items():
            if sid.startswith("v"):
                self.assertEqual(names, {SAFE_LIGHT})
            else:
                self.assertLessEqual(names, set(FOUR))

    def test_places_can_still_be_started_after_a_break(self):
        self.break_effect("Metronome", _error)
        self.v1.execute_mode_swap("Metronome")
        self.frame(3)
        for layers in ((Layer("all", "Metronome"),), (Layer("all", AUTO, ("Metronome",)),),
                       (Layer("pillars", "Metronome"), Layer("horizontals", "Rainbow")),
                       (Layer("all", AUTO, ("Metronome", "Rainbow")),), (Layer("all", AUTO, FOUR),),
                       (Layer("all", AUTO, ("Mosaic", "Tableaux")),), (Layer("all"),)):
            with self.subTest(layers):
                self.assertEqual(self.play_place(*layers), "")
                self.drawn(3)
                named = {n for layer in layers for n in (layer.effect, *layer.allowed)} - {AUTO}
                stage = {s.activ_mode for s in self.mm.segments_list}
                self.assertNotIn("Metronome", stage)
                if named:
                    self.assertLessEqual(stage, named | {SAFE_LIGHT})
                if "Metronome" not in named:
                    self.assertNotIn(SAFE_LIGHT, stage)

    def test_every_effect_broken_still_leaves_light(self):
        for name in list(self.v1.modes):
            self.break_effect(name, _error)
        self.drawn(40)
        self.mm.transitions.set_locked(True)
        self.frame(150)
        for seg in self.mm.segments_list:
            self.assert_safe_light(seg)

    def test_picking_it_by_hand_is_refused_with_the_reason(self):
        self.v1.execute_mode_swap(VICTIM)
        self.break_effect(VICTIM, _error)
        self.frame()
        pick = {"page": "topology", "action": "select_segment_mode", "payload": {"segmentId": "v2", "mode": VICTIM}}
        answer = asyncio.run(self.mm.process_instruction(pick))
        self.assertEqual((answer["applied"], answer["reason"]), (False, "broken_effect"))
        self.assertFalse(self.mm.handle_panel_command({"type": "set_segment_mode", "segment": "v2", "mode": VICTIM}))
        self.assertEqual(self.mm._find_segment_by_name("v2").activ_mode, HEALTHY)
        pick["payload"] = {"segmentId": "v1", "mode": HEALTHY}
        self.assertTrue(asyncio.run(self.mm.process_instruction(pick))["applied"])
        self.frame()
        self.assertTrue(np.all(self.light(self.v1) == self.count % 200 + 20))


class TestTheRestOfTheFrame(ShowCase):
    def test_a_failing_step_does_not_stop_the_picture(self):
        bad = mock.Mock(side_effect=RuntimeError("broken on purpose"))
        self.mm.appli_connector = types.SimpleNamespace(on_frame_tick=bad, active_websockets=())
        for owner, method in ((self.mm.listener, "update"), (self.mm.listener, "begin_display_frame"),
                              (Mode_master.TransitionBridge, "build_music_snapshot"), (self.mm.mood, "update"),
                              (self.mm.transitions, "update")):
            with self.subTest(method), mock.patch.object(owner, method, bad):
                bad.reset_mock()
                self.frame(5)
                self.assertGreaterEqual(bad.call_count, 5)
                self.assert_others_continue()

    def test_a_guard_lets_the_program_be_stopped(self):
        for stop in (KeyboardInterrupt, SystemExit, asyncio.CancelledError):
            with self.assertRaises(stop), StepGuard("test"):
                raise stop()

    def test_a_failure_on_every_frame_is_not_written_on_every_frame(self):
        guard = StepGuard("test")
        logging.getLogger("EffectGuard").disabled = False
        with self.assertLogs("EffectGuard", "ERROR") as logs:
            for _ in range(100):
                with guard:
                    raise RuntimeError("again")
        self.assertEqual(len(logs.records), 1)


class TestMain(unittest.TestCase):
    def test_something_optional_that_fails_or_ends_does_not_raise(self):
        async def fails():
            raise OSError("port 8080 is taken")

        async def ends():
            return None

        with self.assertLogs(level="INFO"):
            asyncio.run(Main.run_optional("Web server", fails()))
            asyncio.run(Main.run_optional("Web app", ends()))

    def test_exit_code(self):
        for result, code in ((Main.CRASHED, 1), (None, 0)):
            with self.subTest(result), mock.patch.object(Main, "parse_arguments"), \
                    mock.patch.object(Main, "main", mock.AsyncMock(return_value=result)):
                self.assertEqual(Main.run_forever(), code)


if __name__ == "__main__":
    unittest.main()
