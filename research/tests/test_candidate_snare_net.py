"""SnareNetAudioAnalyzer was promoted into the main analyzer on 2026-12-25 (run 2026-12-25_snare_net):
the lab class must stay an empty subclass of it. The signal itself is tested in tests/test_snare_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.SnareNetAudioAnalyzer import SnareNetAudioAnalyzer

        self.assertTrue(issubclass(SnareNetAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(SnareNetAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
