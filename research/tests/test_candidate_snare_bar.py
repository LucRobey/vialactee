"""SnareBarAudioAnalyzer was promoted into the main analyzer on 2026-12-22 (run 2026-12-22_bar_snare_without_low):
the lab class must stay an empty subclass of it. The rule itself is tested in tests/test_bar_position_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.SnareBarAudioAnalyzer import SnareBarAudioAnalyzer

        self.assertTrue(issubclass(SnareBarAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(SnareBarAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
