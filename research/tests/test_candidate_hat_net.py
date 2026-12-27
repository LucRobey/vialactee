"""HatNetAudioAnalyzer was promoted into the main analyzer on 2026-12-27 (run 2026-12-27_hat_net): the lab class must stay an empty subclass
of it. The signal itself is tested in tests/test_hat_signal.py. Here too: its truth, two tools (research/truth/build_truth.py)."""
import unittest

import numpy as np

from research.truth.build_truth import second_hat_opinion


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.HatNetAudioAnalyzer import HatNetAudioAnalyzer

        self.assertTrue(issubclass(HatNetAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(HatNetAudioAnalyzer) if not n.startswith("_")], [])


class TestSecondHatOpinion(unittest.TestCase):
    ROWS = [[1.0, 0.9, "M1"], [2.0, 0.9, "M1"], [3.0, 0.8, "M1"]]

    def test_a_ride_or_a_crash_is_neither_a_hi_hat_nor_a_mistake(self):
        out = second_hat_opinion(self.ROWS, [[1.01, 0.0], [2.0, 0.0], [5.0, 0.0]], np.array([1.0, 2.0, 3.0]), np.array([5.0, 8.0]))
        self.assertEqual({t: lv for t, _, lv in out}, {1.0: "M2", 2.0: "M2", 3.0: "M1", 5.0: "W", 8.0: "W"})

    def test_a_song_where_the_tools_disagree_stays_with_one_tool(self):
        other = [[t, 0.0] for t in (1.0, 5.0, 6.0, 7.0, 8.0)]
        self.assertEqual(second_hat_opinion(self.ROWS, other, np.array([1.0, 2.0, 3.0]), np.array([9.0])), self.ROWS)


if __name__ == "__main__":
    unittest.main()
