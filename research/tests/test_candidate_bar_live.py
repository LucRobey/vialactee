"""BarLiveAudioAnalyzer was promoted into the main analyzer on 2026-12-29 (run 2026-12-29_bar_position_live): the lab class must stay an
empty subclass of it. The signal itself is tested in tests/test_bar_position_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.BarLiveAudioAnalyzer import BarLiveAudioAnalyzer

        self.assertTrue(issubclass(BarLiveAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(BarLiveAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
