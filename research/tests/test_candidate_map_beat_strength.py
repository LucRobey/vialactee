"""MapBeatStrengthAudioAnalyzer was promoted into the main analyzer on 2026-12-22 (run 2026-12-22_beat_strength_map):
the lab class must stay an empty subclass of it. The scale itself is tested in tests/test_beat_strength_signal.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.MapBeatStrengthAudioAnalyzer import MapBeatStrengthAudioAnalyzer

        self.assertTrue(issubclass(MapBeatStrengthAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(MapBeatStrengthAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
