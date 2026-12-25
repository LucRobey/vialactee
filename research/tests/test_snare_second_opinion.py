"""A snare may grade only when both drum tools hear it (research/truth/build_truth.py)."""
import unittest

import numpy as np

from research.truth.build_truth import second_snare_opinion


class TestSecondSnareOpinion(unittest.TestCase):
    ROWS = [[1.0, 0.9, "M1"], [2.0, 0.9, "M1"], [3.0, 0.8, "M1"], [4.0, 0.4, "W"]]

    def test_both_tools_make_it_checked_and_one_tool_never_does(self):
        out = second_snare_opinion(self.ROWS, [[1.02, 0.0], [2.01, -1.0], [4.0, -2.0], [9.0, -3.0]], np.array([1.0, 2.0, 3.0, 7.0]))
        self.assertEqual({t: lv for t, _, lv in out}, {1.0: "M2", 2.0: "M2", 3.0: "M1", 4.0: "W", 7.0: "W", 9.0: "W"})
        self.assertEqual(out, sorted(out))

    def test_a_song_where_the_tools_disagree_stays_with_one_tool(self):
        self.assertEqual(second_snare_opinion(self.ROWS, [[1.0, 0.0], [5.0, 0.0], [6.0, 0.0], [7.0, 0.0]], np.array([1.0, 2.0, 3.0])), self.ROWS)


if __name__ == "__main__":
    unittest.main()
