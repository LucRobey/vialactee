"""
tests/test_beat_strength_signal.py
music/BeatStrengthSignal.py: the `beat_strength` slot (docs/contracts/music_analyzer_contract.md section 6).

Driven with scripted band rises, so the rule is checked without any audio: the slot waits for the speakers, a hit as
loud as the song's loud hits reads 1, a hit 13 dB or more under them reads 0 and one 7 dB under reads in between, the value
comes out at speaker time and stays in 0..1, a reset forgets everything, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import unittest

import numpy as np

from music.BeatStrengthSignal import BeatStrengthSignal
from music.MusicSignals import MusicSignals

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)


def _run(seconds, hits=None, bs=None, sig=None, every=15):
    """Rise of the four lowest bands: 1000 (30 dB) on every `every`-th tick, 0 elsewhere, except the ticks given in
    `hits` ({tick: rise}). Returns the slot on every tick."""
    bs = bs or BeatStrengthSignal(LOOKAHEAD)
    sig = sig or MusicSignals()
    hits = hits or {}
    rises = np.zeros(32)
    seen = []
    for k in range(int(seconds * FPS)):
        rises[:4] = hits.get(k, 1000.0 / 4 if k % every == 0 else 0.0)
        bs.update(k / FPS, 1.0 / FPS, rises, sig)
        seen.append(sig.beat_strength)
    return seen, bs, sig


class TestBeatStrengthSignal(unittest.TestCase):
    def test_slot_waits_until_the_music_reaches_the_speakers(self):
        seen, _, _ = _run(2.0)
        self.assertTrue(all(v is None for v in seen[:LEAD - 1]))
        self.assertIsNotNone(seen[LEAD + 1])

    def test_loud_soft_and_middle_hits(self):
        # steady loud hits every 15 ticks; at 300 a soft one (13 dB under), at 330 a middle one (7 dB under)
        seen, _, _ = _run(8.0, hits={300: 50.0 / 4, 330: 200.0 / 4})
        v = np.array([np.nan if x is None else x for x in seen])
        self.assertEqual(v[270 + LEAD], 1.0)                       # a loud hit, at speaker time
        self.assertEqual(v[300 + LEAD], 0.0)                       # 13 dB under the loud hits
        self.assertAlmostEqual(v[330 + LEAD], 5.0 / 9.0, delta=0.06)     # 7 dB under: (-7 + 12) / 9
        self.assertLess(v[270 + LEAD + 7], 0.05)                   # nothing within 67 ms: no drum hit there

    def test_values_stay_between_zero_and_one(self):
        rng = np.random.default_rng(3)
        hits = {int(k): float(r) for k, r in zip(rng.integers(0, 480, 120), rng.uniform(0.0, 5000.0, 120))}
        seen, _, _ = _run(8.0, hits=hits, every=7)
        v = [x for x in seen if x is not None]
        self.assertTrue(v)
        self.assertTrue(all(0.0 <= x <= 1.0 for x in v))

    def test_reset_forgets_everything(self):
        _, bs, sig = _run(3.0)
        bs.reset()
        sig.clear()
        seen, _, _ = _run(0.5, bs=bs, sig=sig)
        self.assertTrue(all(v is None for v in seen))

    def test_axiom_02_a_tick_allocates_nothing(self):
        _, bs, sig = _run(4.0)                                       # steady state: the ring is full
        rises = np.zeros(32)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(240, 540):
            rises[:4] = 250.0 if k % 15 == 0 else 0.0
            bs.update(k / FPS, 1.0 / FPS, rises, sig)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "BeatStrengthSignal.py" in s.traceback[0].filename]
        grown = sum(s.size_diff for s in stats if s.size_diff > 0)
        self.assertLess(grown, 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
