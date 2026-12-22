"""DrumsLevelAudioAnalyzer was promoted into the main analyzer on 2026-12-22 (run 2026-12-22_drums_level_rises):
the lab class must stay an empty subclass of it. The signal itself is tested in tests/test_drums_level_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.DrumsLevelAudioAnalyzer import DrumsLevelAudioAnalyzer

        self.assertTrue(issubclass(DrumsLevelAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(DrumsLevelAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
