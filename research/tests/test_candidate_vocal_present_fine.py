"""VocalPresentFineAudioAnalyzer was promoted into the main analyzer on 2026-12-23 (run 2026-12-23_vocal_present_fine_notes):
the lab class must stay an empty subclass of it. The signal itself is tested in tests/test_vocal_present_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.VocalPresentFineAudioAnalyzer import VocalPresentFineAudioAnalyzer

        self.assertTrue(issubclass(VocalPresentFineAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(VocalPresentFineAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
