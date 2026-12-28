"""The truth and the grading of `riser` (four measurements must agree; whole climbs are counted; an answer where they disagree is neither right nor
wrong), and the lab class of the run 2026-12-28_riser_climb, promoted on 2026-12-28: it must stay an empty subclass of the main analyzer.
The signal is tested in tests/test_riser_signal.py."""
import unittest

import numpy as np

from research.scoreboard import grade
from research.truth import risers


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.RiserClimbAudioAnalyzer import RiserClimbAudioAnalyzer

        self.assertTrue(issubclass(RiserClimbAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(RiserClimbAudioAnalyzer) if not n.startswith("_")], [])


class TestRiserTruth(unittest.TestCase):
    def test_the_four_must_agree(self):
        up, flat, loud = np.r_[np.full(200, 10.0), np.linspace(10.0, 12.0, 120), np.full(200, 12.0)], np.full(520, 10.0), np.zeros(520)
        sure = [r for r in risers.risers([(up, up, loud), (up, up, loud)]) if r["level"] == "M2"]
        self.assertEqual(len(sure), 1)
        self.assertTrue(sure[0]["start"] < 12.0 and sure[0]["end"] > 14.0)
        lane = risers.risers([(up, up, loud), (up, flat, loud)])
        self.assertEqual({r["level"] for r in lane}, {"W"})

    def test_whole_climbs_are_counted(self):
        lane = [{"start": 10.0, "end": 15.0, "level": "M2"}, {"start": 30.0, "end": 35.0, "level": "M2"}, {"start": 50.0, "end": 55.0, "level": "W"}]
        est = np.zeros(6000, dtype=bool)
        for a, b in ((13, 15), (52, 53), (80, 81)):                  # found, not graded, false alarm
            est[a * 60:b * 60] = True
        score = grade.climb_score(est, lane, 60.0)
        self.assertEqual((score["n_found"], score["n_truth"], score["n_false"]), (1, 2, 1))
        self.assertAlmostEqual(score["f1"], 0.5)
        self.assertTrue(np.isnan(grade.climb_score(est, lane[2:], 60.0)["f1"]))


if __name__ == "__main__":
    unittest.main()
