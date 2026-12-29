"""Candidate NewPartAudioAnalyzer (run 2026-12-29_new_part): a new part is announced once, soon after the sound changes."""
import unittest

import numpy as np

from research.experiments.models.NewPartAudioAnalyzer import LEVELS, LONG, SHORT, NewPartAudioAnalyzer


def marks(levels: np.ndarray) -> list:
    """The rule alone, one row of eleven levels per 0.1 s. Times in seconds."""
    a, n = NewPartAudioAnalyzer.__new__(NewPartAudioAnalyzer), len(LEVELS)
    a._np_ring = np.zeros((SHORT + LONG, n))
    a._np_block, a._np_now, a._np_before = np.zeros(n), np.zeros(n), np.zeros(n)
    a._np_clear()
    out = []
    for i, row in enumerate(levels):
        a._np_block[:] = row
        a._np_since += 0.1
        if a._np_push():
            out.append((i + 1) / 10)
    return out


class TestNewPart(unittest.TestCase):
    def setUp(self):
        self.song = 0.3 + 0.02 * np.random.default_rng(0).standard_normal((600, len(LEVELS)))      # 60 s, almost still

    def test_a_steady_song_has_no_new_part(self):
        self.assertEqual(marks(self.song), [])

    def test_a_change_is_announced_once_within_two_seconds(self):
        self.song[300:] += 0.4
        got = marks(self.song)
        self.assertEqual(len(got), 1)
        self.assertTrue(30.0 < got[0] <= 32.0, got)

    def test_two_marks_are_at_least_ten_seconds_apart(self):
        for k in range(0, 600, 60):
            self.song[k:k + 30] += 0.5
        self.assertTrue(all(b - a >= 10.0 for a, b in zip(marks(self.song), marks(self.song)[1:])))

    def test_it_answers_yes_or_no_once_the_music_is_heard(self):
        from research.scoreboard.record import record_track
        t = np.arange(44100 * 3) / 44100
        rec = record_track((0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32), analyzer_class=NewPartAudioAnalyzer)
        said = rec["section_change"][np.isfinite(rec["section_change"])]
        self.assertTrue(len(said) and set(np.unique(said)) <= {0.0, 1.0})


if __name__ == "__main__":
    unittest.main()
