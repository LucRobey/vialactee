"""BassLevelAudioAnalyzer was promoted into the main analyzer on 2026-12-22 (run 2026-12-22_bass_level_low_bands):
the lab class must stay an empty subclass of it. The signal itself is tested in tests/test_bass_level_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.BassLevelAudioAnalyzer import BassLevelAudioAnalyzer

        self.assertTrue(issubclass(BassLevelAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(BassLevelAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
