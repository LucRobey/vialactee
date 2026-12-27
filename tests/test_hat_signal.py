"""music/HatSignal.py, the `hat` slot (contract section 6): waits for the speakers, writes each hit at its instant, no array per tick (AXIOM-02).
How well it hears hi-hats is measured on the 20 songs (research/scoreboard)."""
import tracemalloc
import unittest

import numpy as np

from music.HatSignal import HatSignal
from music.SnareSignal import LATE, SnareSignal

FPS = 60


class Record:
    hat = None


def new(lookahead):
    return HatSignal(SnareSignal(32, lookahead), 32, lookahead)


def play(hat, seconds, hits=()):
    """The memory of the network is made up so that the score is -5, and +3 four ticks after each hit (what the network was taught)."""
    rec, out, bands = Record(), [], np.full(32, 2.0)
    unit = hat._out / float(hat._out @ hat._out)
    at = {round(h * FPS) + LATE for h in hits}
    for k in range(int(seconds * FPS)):
        score = 3.0 if k in at else -5.0
        hat._snare._h[:] = unit * (score - hat._out_b)
        hat.update(k / FPS, 1 / FPS, bands, rec)
        out.append(rec.hat)
    return out


class TestHatSignal(unittest.TestCase):
    HITS = (4.0, 4.25, 4.5, 4.55)              # the last one comes too soon after the one before

    def test_none_until_the_speakers_play_then_each_hit_at_its_instant(self):
        for lookahead, late in ((1.0, 0.0), (0.0, 5 / FPS)):
            out = play(new(lookahead), 7.0, self.HITS)
            first = int(lookahead * FPS)
            self.assertTrue(all(v is None for v in out[: max(0, first - 1)]))
            self.assertTrue(all(0.0 <= v <= 1.0 for v in out[first + 2:]))
            at = [k / FPS - lookahead for k, v in enumerate(out) if v]
            self.assertEqual(len(at), 3, at)
            for t, h in zip(at, self.HITS):
                self.assertLess(abs(t - h - late), 0.02)

    def test_reset_forgets(self):
        hat = new(0.0)
        first = play(hat, 3.0, (2.0,))
        hat.reset()
        self.assertEqual(play(hat, 3.0, (2.0,)), first)

    def test_a_snare_network_that_does_not_fit_leaves_the_slot_empty(self):
        hat, rec = HatSignal(SnareSignal(16, 0.0), 16, 0.0), Record()
        hat.reset()
        hat.update(0.0, 1 / FPS, np.ones(16), rec)
        self.assertIsNone(rec.hat)

    def test_no_array_per_tick(self):
        hat, rec, bands = new(0.0), Record(), np.full(32, 3.0)
        for k in range(200):
            hat.update(k / FPS, 1 / FPS, bands, rec)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(200, 500):
            hat.update(k / FPS, 1 / FPS, bands, rec)
        grown = sum(d.size_diff for d in tracemalloc.take_snapshot().compare_to(before, "filename") if "HatSignal.py" in d.traceback[0].filename)
        tracemalloc.stop()
        self.assertLess(grown, 4096)


if __name__ == "__main__":
    unittest.main()
