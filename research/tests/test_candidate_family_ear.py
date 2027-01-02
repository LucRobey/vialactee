"""FamilyEarAudioAnalyzer was promoted into the main analyzer on 2026-12-29 (run 2026-12-29_family_ear): the lab class must stay an
empty subclass of it. The signal itself is tested in tests/test_family_ear.py."""
import unittest


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.FamilyEarAudioAnalyzer import FamilyEarAudioAnalyzer

        self.assertTrue(issubclass(FamilyEarAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(FamilyEarAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
