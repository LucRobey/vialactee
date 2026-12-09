"""The candidate of run 2026-12-09_bar_profile (work list M28), promoted into music/BarPositionSignal.py on 2026-12-09.
The rule itself is tested in tests/test_bar_position_signal.py."""
import unittest


class TestChordBar(unittest.TestCase):
    def test_candidate_class_is_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.ChordBarAudioAnalyzer import ChordBarAudioAnalyzer
        self.assertTrue(issubclass(ChordBarAudioAnalyzer, MultiBandOnsetAudioAnalyzer))


if __name__ == "__main__":
    unittest.main()
