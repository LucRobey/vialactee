"""FalseVoicesAudioAnalyzer (run 2026-12-29_false_voices, archived): the level goes down when the networks of `vocal_present` hear no voice, never up."""
import types
import unittest

from research.experiments.models.FalseVoicesAudioAnalyzer import CheckedEar


class TestCheckedEar(unittest.TestCase):
    def test_the_level_only_goes_down(self):
        voice = types.SimpleNamespace(score=0.0)
        checked = CheckedEar(types.SimpleNamespace(voice_level=0.8, available=True, stepped=True), voice)
        seen = []
        for voice.score in (-1e6, -6.0, -3.0, 0.0, 6.0, 1e6):
            seen.append(checked.voice_level)
        self.assertEqual(seen, sorted(seen))
        self.assertLess(seen[0], 1e-6)
        self.assertAlmostEqual(seen[2], 0.4)
        self.assertLessEqual(seen[-1], 0.8)


if __name__ == "__main__":
    unittest.main()
