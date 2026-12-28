"""Candidate `beats_per_bar` (run 2026-12-28_beats_per_bar_three): 3 when the accents repeat every three beats, 4 otherwise, back to 4 for a new song."""
import unittest

import numpy as np

from research.experiments.models.BeatsPerBarAudioAnalyzer import FIRST, Meter


def beats(count, n, seed=0):
    rng = np.random.default_rng(seed)
    strong = (np.arange(n) % count == 0)[:, None]
    return np.abs(rng.normal(0.0, 0.4, (n, 5)) + strong * 2.0)


class TestMeter(unittest.TestCase):
    def said(self, meter, rows):
        out = []
        for row in rows:
            meter.beat(row)
            out.append(meter.beats)
        return out

    def test_three_and_four(self):
        three = self.said(Meter(), beats(3, 120))
        self.assertEqual(set(three[:FIRST - 1]), {4})
        self.assertEqual(set(three[FIRST + 8:]), {3})
        for count in (2, 4, 8):
            self.assertEqual(set(self.said(Meter(), beats(count, 200))), {4})

    def test_it_changes_with_the_music_and_forgets_a_song(self):
        meter = Meter()
        self.assertEqual(self.said(meter, beats(3, 120))[-1], 3)
        self.assertEqual(self.said(meter, beats(4, 200))[-1], 4)
        self.said(meter, beats(3, 200))
        meter.new_song()
        self.assertEqual(meter.beats, 4)

    def test_broken_or_flat_accents_are_safe(self):
        meter = Meter()
        self.assertEqual(set(self.said(meter, np.full((60, 5), np.nan))), {4})
        self.assertEqual(set(self.said(meter, np.zeros((60, 5)))), {4})
        rows = beats(3, 120)
        rows[:, 4] = -1.0                                            # the change of the notes is not known
        self.assertEqual(self.said(Meter(), rows)[-1], 3)


if __name__ == "__main__":
    unittest.main()
