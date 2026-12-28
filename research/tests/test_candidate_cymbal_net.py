"""Candidate `cymbal` (run 2026-12-28_cymbal_net, archived): a hit is one tick long, apart from the next, and broken sound does not stay in its memory."""
import types
import unittest

import numpy as np

from research.experiments.models.CymbalNetAudioAnalyzer import APART_S, Cymbal


class TestCymbal(unittest.TestCase):
    def play(self, cymbal, frames, start=0):
        out = []
        for i, bands in enumerate(frames, start):
            record = types.SimpleNamespace(cymbal=None)
            cymbal.update(i / 60.0, 1.0 / 60.0, bands, record)
            out.append(record.cymbal)
        return np.array(out, dtype=float)

    def test_hits_are_single_ticks_and_apart(self):
        rng, cymbal = np.random.default_rng(0), Cymbal(32, 0.0)
        frames = np.full((1200, 32), 0.05)
        for k in range(60, 1200, 60):
            ring = np.exp(-np.arange(40) / 15.0)[: 1200 - k, None]
            frames[k:k + 40, 20:] += 6.0 * ring * rng.uniform(0.8, 1.2, 12)
        at = np.flatnonzero(self.play(cymbal, frames) > 0)
        self.assertGreater(len(at), 0)
        self.assertTrue((np.diff(at) / 60.0 >= APART_S).all())

    def test_broken_sound_and_reset(self):
        cymbal = Cymbal(32, 0.0)
        first = self.play(cymbal, np.full((100, 32), 0.1))
        self.play(cymbal, np.full((5, 32), np.nan), 100)
        self.assertTrue(np.isfinite(cymbal.score))
        cymbal.reset()
        np.testing.assert_array_equal(self.play(cymbal, np.full((100, 32), 0.1)), first)


if __name__ == "__main__":
    unittest.main()
