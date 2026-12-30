"""music/SectionChangeSignal.py, the `section_change` slot (contract section 6): one mark soon after the sound changes, none in a steady song;
None until the speakers play, forgets on reset, no array per tick (AXIOM-02). How often it is right is measured on the 20 songs
(research/scoreboard)."""
import tracemalloc
import types
import unittest

import numpy as np

from music.SectionChangeSignal import LEVELS, SectionChangeSignal


def play(rows, signal=None, silent_ticks=0):
    """`rows`: the eleven levels, tick by tick. Returns the slot at each tick."""
    signal, out = signal or SectionChangeSignal(), []
    record = types.SimpleNamespace(section_change=None)
    for i, row in enumerate(rows):
        for name, v in zip(LEVELS, row):
            setattr(record, name, float(v) if i >= silent_ticks else None)
        signal.update(1.0 / 60.0, record)
        out.append(record.section_change)
    return out


def marks(rows, **kw):
    return [i / 60.0 for i, v in enumerate(play(rows, **kw)) if v]


class TestSectionChangeSignal(unittest.TestCase):
    def setUp(self):
        self.song = 0.3 + 0.02 * np.random.default_rng(0).standard_normal((3600, len(LEVELS)))      # 60 s, almost still

    def test_a_steady_song_has_no_new_part(self):
        self.assertEqual(marks(self.song), [])

    def test_a_change_is_announced_once_within_two_seconds(self):
        self.song[1800:] += 0.4
        got = marks(self.song)
        self.assertEqual(len(got), 1)
        self.assertTrue(30.0 < got[0] <= 32.0, got)

    def test_two_marks_are_at_least_ten_seconds_apart(self):
        for k in range(0, 3600, 960):                                # 8 s with, 8 s without
            self.song[k:k + 480] += 0.5
        got = marks(self.song)
        self.assertGreater(len(got), 1)
        self.assertTrue(all(b - a >= 10.0 - 0.05 for a, b in zip(got, got[1:])), got)

    def test_none_until_the_speakers_play_and_a_missing_level_is_safe(self):
        said = play(self.song[:600], silent_ticks=300)
        self.assertEqual((said[299], said[300], said[-1]), (None, False, False))
        record = types.SimpleNamespace(**{**dict.fromkeys(LEVELS), "loudness": 0.5, "section_change": None})
        SectionChangeSignal().update(1.0 / 60.0, record)             # brightness is None while nothing sounds
        self.assertIs(record.section_change, False)

    def test_reset_forgets(self):
        self.song[1800:] += 0.4
        signal = SectionChangeSignal()
        first = play(self.song, signal=signal)
        signal.reset()
        self.assertEqual(play(self.song, signal=signal), first)

    def test_no_array_per_tick(self):
        signal = SectionChangeSignal()
        play(self.song[:900], signal=signal)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        play(self.song[:900], signal=signal)
        grown = sum(d.size_diff for d in tracemalloc.take_snapshot().compare_to(before, "filename") if "SectionChangeSignal.py" in d.traceback[0].filename)
        tracemalloc.stop()
        self.assertLess(grown, 4096)


if __name__ == "__main__":
    unittest.main()
