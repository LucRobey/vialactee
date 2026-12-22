"""SubLevelAudioAnalyzer was promoted into the main analyzer on 2026-12-22 (run 2026-12-22_band_sub_level):
the lab class must stay an empty subclass of it. The signal itself is tested in tests/test_sub_level_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.SubLevelAudioAnalyzer import SubLevelAudioAnalyzer

        self.assertTrue(issubclass(SubLevelAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(SubLevelAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
