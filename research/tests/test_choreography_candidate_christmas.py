"""Tests of the Christmas lab modes: they draw, keep moving, never flash too fast, agree between segments, go dark in
silence, are cheap, and need nothing from the music.
"""
import importlib
import time
import unittest

import numpy as np

from research.choreography.layout import load_layout
from research.choreography.profile import FLASH_LIMIT, flashes_per_second, light

NAMES = ("Santa_train_mode", "Santa_sleigh_mode", "Grinch_mode", "Snowball_fight_mode", "Snow_globe_mode",
         "Christmas_trees_mode", "Fireplace_mode", "Northern_lights_mode", "Advent_calendar_mode", "Christmas_party_mode")
FPS = 60.0
LAYOUT = load_layout()
ALT = 1.0 - LAYOUT.xy[:, 1] / 245.0
ZONES = (ALT >= 0, ALT < 1 / 3, (ALT >= 1 / 3) & (ALT <= 2 / 3), ALT > 2 / 3)


class _Context:
    energy, beat_trust, salience, is_silent = 0.6, 0.0, 0.0, False


class _Listener:
    signals = None

    def __init__(self, fps: float = FPS) -> None:
        self.dt, self.context, self.band_flux, self.beat_count = 1.0 / fps, _Context(), np.zeros(16), 0


def load(name):
    return getattr(importlib.import_module(f"research.choreography.candidates.{name}"), name)


def draw(name, seconds, script=None, fps=FPS):
    listener = _Listener(fps)
    modes, buffers = [], []
    for seg in LAYOUT.segments:
        rgb = np.zeros((seg.size, 3), dtype=np.int32)
        mode = load(name)(name, seg.name, listener, None, list(range(seg.size)), rgb, {"tags": seg.tags, "orientation": seg.orientation})
        mode.start()
        modes.append(mode)
        buffers.append(rgb)
    frames = np.zeros((int(seconds * fps), LAYOUT.total, 3), dtype=np.uint8)
    for i in range(len(frames)):
        if script is not None:
            script(i, listener)
        for seg, mode, rgb in zip(LAYOUT.segments, modes, buffers):
            mode.run()
            frames[i, seg.offset : seg.offset + seg.size] = rgb
    return frames, modes


class TestChristmas(unittest.TestCase):
    def test_a_whole_loop_is_lit_moves_and_does_not_flash(self):
        for name in NAMES:
            with self.subTest(mode=name):
                frames, _ = draw(name, 325.0 if name == "Christmas_party_mode" else 65.0, lambda i, li: setattr(li.context, "energy", 1.0))
                emitted = light(frames)
                worst = max(flashes_per_second(emitted[:, z].mean(axis=1), FPS) for z in ZONES)
                self.assertLessEqual(worst, FLASH_LIMIT)
                each_second = frames[:: int(FPS)].astype(np.int16)
                still = np.abs(np.diff(each_second, axis=0)).max(axis=(1, 2)) < 10
                self.assertLess(still.mean(), 0.1, "frozen")
                dark = emitted.max(axis=1) < 0.02
                self.assertLess(dark.mean(), 0.1, "dark")

    def test_silence_goes_dark_and_comes_back(self):
        for name in NAMES:
            with self.subTest(mode=name):
                frames, _ = draw(name, 10.0, lambda i, li: setattr(li.context, "is_silent", 120 < i < 420))
                self.assertLess(int(frames[415].max()), 6)
                self.assertGreater(int(frames[540:].max()), 60)

    def test_same_start_same_show(self):
        for name in NAMES:
            with self.subTest(mode=name):
                np.testing.assert_array_equal(draw(name, 8.0)[0], draw(name, 8.0)[0])

    def test_cheap_enough(self):
        for name in NAMES:
            with self.subTest(mode=name):
                t0 = time.perf_counter()
                draw(name, 20.0, fps=30.0)
                self.assertLess(1000.0 * (time.perf_counter() - t0) / 600, 5.0)          # ms for the whole installation

    def test_no_array_is_created_while_drawing(self):
        import tracemalloc
        for name in NAMES:
            with self.subTest(mode=name):
                _, modes = draw(name, 1.0)
                for m in modes:
                    m.run()
                tracemalloc.start()
                a = tracemalloc.take_snapshot()
                for _ in range(200):
                    for m in modes:
                        m.run()
                grown = sum(s.size_diff for s in tracemalloc.take_snapshot().compare_to(a, "filename") if "candidates" in s.traceback[0].filename)
                tracemalloc.stop()
                self.assertLess(grown, 20000)


class TestAdvent(unittest.TestCase):
    def test_there_are_24_different_windows(self):
        advent = importlib.import_module("research.choreography.candidates.Advent_calendar_mode")
        self.assertEqual(sorted(advent.NUMBERS), list(range(1, 25)))
        self.assertEqual(sum(advent.WINDOWS.values()), 24)


if __name__ == "__main__":
    unittest.main()
