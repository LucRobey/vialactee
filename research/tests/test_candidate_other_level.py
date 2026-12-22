"""Candidate OtherLevelAudioAnalyzer (run 2026-12-22_other_level_mid): the slot waits for the speakers, stays in range, a held
note counts and a short hit does not."""
import types
import unittest

import numpy as np

from research.experiments.models.OtherLevelAudioAnalyzer import OtherLevel

FPS = 60


def _run(sound, ticks, lookahead=1.0):
    front = types.SimpleNamespace(multiband_fft_values=np.zeros(32))
    record = types.SimpleNamespace(loudness=None, other_level=None)
    signal, seen = OtherLevel(front, lookahead), []
    for k in range(ticks):
        front.multiband_fft_values[:] = sound(k)
        if k >= lookahead * FPS:
            record.loudness = 0.5
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.other_level)
    return seen


class TestOtherLevel(unittest.TestCase):
    def test_it_waits_for_the_speakers_and_stays_in_range(self):
        seen = _run(lambda k: 1e6 if k % 90 > 45 else 0.0, 300)
        self.assertTrue(all(v is None for v in seen[:60]))
        self.assertTrue(all(0.0 <= v <= 1.0 for v in seen[60:]))

    def test_a_held_note_counts_and_a_short_hit_does_not(self):
        self.assertGreater(_run(lambda k: 200.0, 120)[-1], 0.6)
        self.assertEqual(max(_run(lambda k: 200.0 if 60 <= k < 67 else 0.0, 200)[60:]), 0.0)


if __name__ == "__main__":
    unittest.main()
