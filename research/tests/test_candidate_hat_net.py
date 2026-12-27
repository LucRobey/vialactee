"""Candidate `hat` (run 2026-12-27_hat_net): waits for the speakers, stays in range, forgets on reset. And its truth: two tools (research/truth/build_truth.py)."""
import unittest

import numpy as np

from music.SnareSignal import LATE
from research.experiments.models.HatNetAudioAnalyzer import Hat
from research.truth.build_truth import second_hat_opinion

FPS = 60


class Record:
    hat = None


def play(hat, seconds, hits=()):
    """The memory of the network is made up so that the score is -5, and +3 four ticks after each hit (what the network was taught)."""
    rec, out, bands = Record(), [], np.full(32, 2.0)
    unit = hat._out / float(hat._out @ hat._out)
    at = {round(h * FPS) + LATE for h in hits}
    for k in range(int(seconds * FPS)):
        score = 3.0 if k in at else -5.0
        hat.update(k / FPS, 1 / FPS, bands, unit * (score - hat._out_b), rec)
        out.append(rec.hat)
    return out


class TestHat(unittest.TestCase):
    HITS = (4.0, 4.25, 4.5, 4.55)              # the last one comes too soon after the one before

    def test_none_until_the_speakers_play_then_each_hit_at_its_instant(self):
        for lookahead, late in ((1.0, 0.0), (0.0, 5 / FPS)):
            out = play(Hat(32, lookahead), 7.0, self.HITS)
            first = int(lookahead * FPS)
            self.assertTrue(all(v is None for v in out[: max(0, first - 1)]))
            self.assertTrue(all(0.0 <= v <= 1.0 for v in out[first + 2:]))
            at = [k / FPS - lookahead for k, v in enumerate(out) if v]
            self.assertEqual(len(at), 3, at)
            for t, h in zip(at, self.HITS):
                self.assertLess(abs(t - h - late), 0.02)

    def test_reset_forgets(self):
        hat = Hat(32, 0.0)
        first = play(hat, 3.0, (2.0,))
        hat.reset()
        self.assertEqual(play(hat, 3.0, (2.0,)), first)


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
