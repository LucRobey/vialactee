"""The lab class of the run 2026-12-29_new_part, promoted on 2026-12-30: it must stay an empty subclass of the main analyzer.
The signal is tested in tests/test_section_change_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.NewPartAudioAnalyzer import NewPartAudioAnalyzer

        self.assertTrue(issubclass(NewPartAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(NewPartAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
