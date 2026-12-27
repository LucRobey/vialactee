"""BassPresentAudioAnalyzer was promoted into the main analyzer on 2026-12-27 (run 2026-12-27_bass_present_simple): the lab class must stay an empty
subclass of it. The signal itself is tested in tests/test_bass_present_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.BassPresentAudioAnalyzer import BassPresentAudioAnalyzer

        self.assertTrue(issubclass(BassPresentAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(BassPresentAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
