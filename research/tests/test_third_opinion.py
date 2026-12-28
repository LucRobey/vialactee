"""A tom or a cymbal may grade only when ADTOF, in the mix and in the drum stem, and LarsNet hear it (research/truth/third_opinion.py)."""
import unittest

import numpy as np

from research.truth.third_opinion import ENOUGH, check, jumps


class TestThirdOpinion(unittest.TestCase):
    def test_all_must_hear_it(self):
        t = [float(i) for i in range(1, ENOUGH + 4)]
        rows = check([[x, 0.9] for x in t], t[:-1] + [50.0], t[:ENOUGH] + [t[-1], 60.0])
        level = {r[0]: r[2] for r in rows}
        self.assertEqual({level[x] for x in t[:ENOUGH]}, {"M2"})
        self.assertEqual((level[t[ENOUGH]], level[t[-1]], level[50.0]), ("M1", "W", "W"))
        self.assertNotIn(60.0, level)
        self.assertEqual(rows, sorted(rows))

    def test_a_handful_cannot_grade_a_song(self):
        t = [float(i) for i in range(1, ENOUGH)]
        self.assertEqual({r[2] for r in check([[x, 0.9] for x in t], t, t)}, {"M1"})
        self.assertEqual(check([], [], []), [])

    def test_a_jump_not_a_held_or_a_faint_sound(self):
        level = np.full(400, -60.0)
        level[100:140] = np.linspace(-10.0, -40.0, 40)
        level[200:240] = -55.0
        level[300:380] = np.linspace(-60.0, -30.0, 80)                # swells slowly
        self.assertEqual(jumps(level, -10.0).tolist(), [1.0])


if __name__ == "__main__":
    unittest.main()
