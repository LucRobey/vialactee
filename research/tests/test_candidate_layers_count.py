"""How the scoreboard grades `layers` (the count of the four lanes, checked only while two tools agree on all four), and the lab class of the run
2026-12-28_layers_count, promoted on 2026-12-28: it must stay an empty subclass of the main analyzer. The signals are tested in tests/test_layers_signal.py."""
import unittest

import numpy as np

from research.scoreboard.scoreboard import SPEC, grade_signal


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.LayersCountAudioAnalyzer import LayersCountAudioAnalyzer

        self.assertTrue(issubclass(LayersCountAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(LayersCountAudioAnalyzer) if not n.startswith("_")], [])


class TestLayersGrading(unittest.TestCase):
    SIG = next(s for s in SPEC["signals"] if s["name"] == "layers")

    def graded(self, second_bass):
        n = 1200                                                     # 60 s: the drums, then drums and bass from 30 s on
        on, off = np.full(n, -10.0), np.full(n, -90.0)
        bass = np.r_[off[:600], on[600:]]
        curves = {"loud_db": np.zeros(n) - 5.0, "layers": np.zeros(n)}
        for family, db in (("drums", on), ("bass", bass), ("vocals", off), ("other", off)):
            curves[f"stem_{family}_db"] = curves[f"stem_{family}_db_2"] = db
        curves["stem_bass_db_2"] = second_bass(bass, off)
        whole, half = [{"start": 0.0, "end": 60.0, "level": "M1"}], [{"start": 30.0, "end": 60.0, "level": "M1"}]
        truth = {"beats": [], "regions": {"drums_present": whole, "kick_present": whole, "bass_present": half}}
        return grade_signal(self.SIG, np.ones(3600), truth, curves, 60.0)

    def test_the_count_of_the_lanes_where_two_tools_agree(self):
        both = self.graded(lambda bass, off: bass)
        self.assertAlmostEqual(both["checked"], 0.5, delta=0.02)
        self.assertAlmostEqual(both["detail"]["within_one"], 1.0)
        first_half_only = self.graded(lambda bass, off: off)         # the second tool never hears the bass
        self.assertAlmostEqual(first_half_only["checked"], 1.0, delta=0.02)
        self.assertAlmostEqual(first_half_only["all"], 0.5, delta=0.02)


if __name__ == "__main__":
    unittest.main()
