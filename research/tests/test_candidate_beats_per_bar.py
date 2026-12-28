"""BeatsPerBarAudioAnalyzer was promoted into the main analyzer on 2026-12-28 (run 2026-12-28_beats_per_bar_three): the lab class must stay an
empty subclass of it. The signal itself is tested in tests/test_beats_per_bar_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.BeatsPerBarAudioAnalyzer import BeatsPerBarAudioAnalyzer

        self.assertTrue(issubclass(BeatsPerBarAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(BeatsPerBarAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
