"""
tests/test_live_beat_planner.py
music/LiveBeatPlanner.py and music/TapTempo.py: the beats when the sound is live (rhythm_engine.md section 2.D3).

Driven with a scripted analyzer: hits every 30 ticks (120 BPM), heard DELAY late and lit LED late. A beat must be sent
early enough for the lamps to light on the hit itself; a jump in the music is followed; silence stops the beats; the
Tap key overrules the guess until Auto or a silence; a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np

from music.api import Listener
from music.BeatPlanner import BeatPlanner
from music.LiveBeatPlanner import LiveBeatPlanner, make_beat_planner
from music.TapTempo import TapTempo
from tools.listener_config import build_listener_infos

FPS = 60
DELAY, LED = 0.06, 0.09
SIZE = 512


def _analyzer(bpm=120.0, half=False):
    return SimpleNamespace(
        dE=np.zeros(32), bpm=bpm, lookahead_seconds=0.0, hardware_latency=LED,
        ingestion=SimpleNamespace(dynamic_audio_latency=DELAY), speaker_phase=0.25, _fly_count=9,
        _octave=SimpleNamespace(half=half),
        beat_count=0, is_beat=False, is_real_beat=False, is_dropped_beat=False, current_beat_tag="Bass/Kick",
        odf_fps=60.0, odf_buffer_size=SIZE, odf_buffer=np.zeros(SIZE), rolling_flux_baseline=0.1,
        config=SimpleNamespace(real_beat_baseline_ratio=0.5, real_beat_energy_floor=5.0),
        nb_bands=32, band_flux_buffer=np.zeros((SIZE, 32)), band_flux_write_idx=0,
        kick_bands=[0, 1, 2], snare_mid_bands=[4, 5, 6], hat_bands=[22, 23])


def _run(p, a, hits, seconds, start=0, quiet=(), on_tick=None):
    """`hits`: times of the hits in the room. Returns the times the lamps light, the phases and the real flags."""
    ticks = {int(round(h * FPS)) for h in hits}
    lit, phases, real = [], [], []
    for k in range(int(start * FPS), int((start + seconds) * FPS)):
        t = k / FPS                                          # this sound was in the room at t; it is analysed DELAY later
        silent = any(x <= t < y for x, y in quiet)
        a.dE[:] = 0.0 if silent else 0.02
        if k in ticks and not silent:
            a.dE[:4] += 3.0
        a.odf_buffer[:-1] = a.odf_buffer[1:]
        a.odf_buffer[-1] = 100.0 if (k in ticks and not silent) else 0.0
        a.is_beat = False
        if on_tick is not None:
            on_tick(t)
        p.play(a, t + DELAY, a.beat_count)
        if a.is_beat:
            lit.append(t + DELAY + LED)
            real.append(a.is_real_beat)
        phases.append(p.phase_and_bpm(a)[0])
    return np.array(lit), phases, real


def _far(lit, hits):
    """How far each light is from the nearest hit."""
    return np.array([np.min(np.abs(np.asarray(hits) - x)) for x in lit])


class TestLiveBeatPlanner(unittest.TestCase):
    def test_the_delay_chooses_the_planner(self):
        self.assertIsInstance(make_beat_planner(0.0), LiveBeatPlanner)
        self.assertIs(type(make_beat_planner(5.0)), BeatPlanner)

    def test_the_lamps_light_on_the_hits(self):
        p, a, hits = LiveBeatPlanner(), _analyzer(), np.arange(0.1, 40, 0.5)
        lit, phases, real = _run(p, a, hits, 30)
        late = lit[lit > 8]
        self.assertLess(_far(late, hits).max(), 0.02)
        self.assertEqual(len(late), int(np.sum((hits > 8) & (hits < 30 + DELAY + LED - 0.02))))
        self.assertEqual(a.beat_count, len(lit))
        self.assertTrue(all(real[-20:]))
        self.assertGreaterEqual(min(phases), 0.0)
        self.assertLess(max(phases), 1.0)

    def test_a_jump_in_the_music_is_followed_within_eight_seconds(self):
        p, a = LiveBeatPlanner(), _analyzer()
        hits = np.concatenate((np.arange(0.1, 20, 0.5), np.arange(20.35, 45, 0.5)))      # half a beat off or so
        lit, _, _ = _run(p, a, hits, 40)
        self.assertLess(_far(lit[lit > 28], hits).max(), 0.02)

    def test_silence_stops_the_beats_and_music_brings_them_back(self):
        p, a, hits = LiveBeatPlanner(), _analyzer(), np.arange(0.1, 60, 0.5)
        lit, _, _ = _run(p, a, hits, 50, quiet=[(20, 32)])
        self.assertEqual(int(np.sum((lit > 22.5) & (lit < 32))), 0)
        self.assertGreater(int(np.sum(lit > 40)), 18)

    def test_a_doubled_slow_song_lights_every_other_hit(self):
        p, a = LiveBeatPlanner(), _analyzer(bpm=180.0, half=True)
        hits = np.arange(0.0, 50, 1 / 3)
        lit, _, _ = _run(p, a, hits, 45)
        gaps = np.diff(lit[lit > 25])
        self.assertAlmostEqual(float(np.median(gaps)), 2 / 3, delta=0.02)

    def test_a_flywheel_kept_on_a_wrong_tempo_is_let_go(self):
        p, a = LiveBeatPlanner(), _analyzer(bpm=100.0)
        _run(p, a, np.arange(0.1, 40, 0.5), 30)
        self.assertEqual(a._fly_count, 0)

    def test_reset_forgets_everything(self):
        p, a = LiveBeatPlanner(), _analyzer()
        _run(p, a, np.arange(0.1, 40, 0.5), 20)
        p.tap.active = True
        p.reset()
        self.assertFalse(p.playing)
        self.assertFalse(p.tap.active)

    def test_axiom_02_a_tick_allocates_nothing(self):
        p, a, hits = LiveBeatPlanner(), _analyzer(), np.arange(0.1, 60, 0.5)
        _run(p, a, hits, 25)
        tracemalloc.start()
        _run(p, a, hits, 10, start=25)                       # the few numbers it keeps are now counted once
        before = tracemalloc.take_snapshot()
        _run(p, a, hits, 10, start=35)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "BeatPlanner.py" in s.traceback[0].filename]
        self.assertLess(sum(s.size_diff for s in stats), 256, "\n".join(str(s) for s in stats))


class TestTap(unittest.TestCase):
    def test_four_presses_give_tempo_and_position(self):
        tap = TapTempo()
        for i, off in enumerate((0.01, -0.01, 0.01, -0.01)):
            self.assertFalse(tap.active)
            tap.press(100.0 + 0.5 * i + off)
        self.assertTrue(tap.active)
        self.assertAlmostEqual(tap.period, 0.5, delta=0.01)
        self.assertAlmostEqual(tap.base, 101.5, delta=0.01)

    def test_a_bounce_is_one_press_and_a_long_wait_starts_again(self):
        tap = TapTempo()
        tap.press(1.0); tap.press(1.05)
        self.assertEqual(tap.count, 1)
        tap.press(9.0)
        self.assertEqual(tap.count, 1)

    def test_the_music_nudges_the_tapped_beat_only_when_near(self):
        tap = TapTempo()
        for i in range(4):
            tap.press(0.5 * i)
        base = tap.base
        tap.follow(base + 0.25, 0.5)
        self.assertEqual(tap.base, base)
        tap.follow(base + 5.04, 0.5)
        self.assertAlmostEqual(tap.base, base + 5.0 + 0.006, places=6)

    def test_the_tapped_beat_wins_until_auto(self):
        """Hits on every half second; someone taps between them. The lamps follow the hand, then the hits again."""
        p, a, hits = LiveBeatPlanner(), _analyzer(), np.arange(0.1, 60, 0.5)
        taps = list(np.arange(15.35, 18.0, 0.5))

        def on_tick(t):
            if taps and t >= taps[0]:
                p.tap.press(taps.pop(0))
            if t >= 30 and p.tap.active:
                p.tap.release()

        lit, _, _ = _run(p, a, hits, 45, on_tick=on_tick)
        tapped = lit[(lit > 20) & (lit < 29)]
        self.assertGreater(len(tapped), 15)
        self.assertLess(_far(tapped, hits + 0.25).max(), 0.03)
        self.assertLess(_far(lit[lit > 33], hits).max(), 0.02)

    def test_silence_releases_the_tap(self):
        p, a, hits = LiveBeatPlanner(), _analyzer(), np.arange(0.1, 60, 0.5)
        for i in range(4):
            p.tap.press(0.5 * i)
        _run(p, a, hits, 10, quiet=[(5, 10)])
        self.assertFalse(p.tap.active)


class TestTapFromOutside(unittest.TestCase):
    def test_listener_taps_only_when_the_sound_is_live(self):
        infos = build_listener_infos(lookahead_seconds=5.0)
        self.assertIsNone(Listener(infos).tap_beat())
        self.assertFalse(Listener(infos).auto_beat())
        live = Listener({**infos, "fakeDelay": 0.0})
        self.assertEqual(live.tap_beat(), {"taps": 1, "active": False, "bpm": None})
        self.assertTrue(live.auto_beat())

    def test_panel_commands(self):
        from core.PanelCommands import apply_panel_command
        mm = MagicMock()
        self.assertTrue(apply_panel_command(mm, {"type": "tap_beat", "at": 12.5}))
        mm.listener.tap_beat.assert_called_once_with(12.5)
        mm.listener.tap_beat.return_value = None
        self.assertFalse(apply_panel_command(mm, {"type": "tap_beat"}))
        self.assertTrue(apply_panel_command(mm, {"type": "auto_beat"}))


if __name__ == "__main__":
    unittest.main()
