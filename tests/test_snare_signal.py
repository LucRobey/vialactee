"""music/SnareSignal.py, the `snare` slot (contract section 6): waits for the speakers, hears a made-up snare at its instant, no array per tick (AXIOM-02)."""
import tracemalloc
import unittest

import numpy as np

from music.SnareSignal import SnareSignal

FPS = 60


class Record:
    snare = None


def play(snare, seconds, hits=(), lookahead=0.0):
    """Quiet noise in the 32 bands; at each hit every band above the lowest two jumps and dies away in 0.1 s."""
    rng, rec, out = np.random.default_rng(0), Record(), []
    for k in range(int(seconds * FPS)):
        t = k / FPS
        bands = 2.0 + 0.2 * rng.random(32)
        for h in hits:
            if t >= h - 0.02:
                bands[2:] += 60.0 * np.exp(-max(0.0, t - h) / 0.04)
        snare.update(t, 1 / FPS, bands, rec)
        out.append(rec.snare)
    return out


class TestSnareSignal(unittest.TestCase):
    def test_none_until_the_speakers_play(self):
        out = play(SnareSignal(32, 1.0), 2.0)
        self.assertTrue(all(v is None for v in out[:59]))
        self.assertTrue(all(v == 0.0 for v in out[62:]))

    def test_the_hit_is_written_at_its_instant(self):
        for lookahead, late in ((1.0, 0.0), (0.0, 0.083)):
            out = play(SnareSignal(32, lookahead), 8.0, hits=(4.0, 5.0))
            at = [k / FPS - lookahead for k, v in enumerate(out) if v]
            self.assertEqual(len(at), 2, at)
            for t, h in zip(at, (4.0, 5.0)):
                self.assertLess(abs(t - h - late), 0.05)
            self.assertTrue(all(0.0 < v <= 1.0 for v in out if v))

    def test_weights_that_do_not_fit_leave_the_slot_empty(self):
        s = SnareSignal(16, 0.0)
        s.reset()
        s.update(0.0, 1 / FPS, np.ones(16), Record)
        self.assertIsNone(Record.snare)

    def test_reset_forgets(self):
        s = SnareSignal(32, 0.0)
        first = play(s, 3.0, hits=(2.0,))
        s.reset()
        self.assertEqual(play(s, 3.0, hits=(2.0,)), first)

    def test_a_broken_block_of_audio_does_no_lasting_harm(self):
        s, rec = SnareSignal(32, 0.0), Record()
        for k in range(30):
            s.update(k / FPS, 1 / FPS, np.full(32, np.nan if k == 10 else 2.0), rec)
        self.assertTrue(np.isfinite(s.score))
        self.assertEqual(rec.snare, 0.0)

    def test_no_array_per_tick(self):
        s, rec, bands = SnareSignal(32, 0.0), Record(), np.full(32, 3.0)
        for k in range(200):
            s.update(k / FPS, 1 / FPS, bands, rec)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(200, 500):
            s.update(k / FPS, 1 / FPS, bands, rec)
        grown = sum(d.size_diff for d in tracemalloc.take_snapshot().compare_to(before, "filename") if "SnareSignal.py" in d.traceback[0].filename)
        tracemalloc.stop()
        self.assertLess(grown, 4096)


if __name__ == "__main__":
    unittest.main()
