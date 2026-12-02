"""
tests/test_kick_level_signal.py
music/KickLevelSignal.py: the `kick_level` slot (docs/contracts/music_analyzer_contract.md section 6).

Driven with scripted bands and a scripted kick finder, so the rule is checked without any audio: the slot waits for the
speakers, jumps at a kick and falls back, a held low note reads low, the value stays in 0..1, a reset forgets
everything, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import unittest

import numpy as np

from music.KickLevelSignal import KickLevelSignal
from music.MusicSignals import MusicSignals

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)


class FakeKicks:
    """Stands in for BandKickSignals: confirmed kick times, read through kick_count and kick_time."""

    def __init__(self):
        self.times = np.zeros(512)
        self.n = 0

    @property
    def kick_count(self):
        return self.n

    def kick_time(self, i):
        return float(self.times[i % 512])

    def add(self, t):
        self.times[self.n % 512] = t
        self.n += 1


def _run(seconds, kick_ticks=(), held_from=None, kl=None, sig=None, kicks=None):
    """Low bands at 10 except: 1000 for three ticks at each kick tick, 1000 from held_from on (a held note).
    Returns the slot on every tick."""
    kl = kl or KickLevelSignal(LOOKAHEAD)
    sig = sig or MusicSignals()
    kicks = kicks or FakeKicks()
    quiet, loud = np.full(32, 10.0), np.full(32, 10.0)
    loud[:3] = 1000.0
    seen = []
    for k in range(int(seconds * FPS)):
        now = k / FPS
        thump = any(0 <= k - j <= 2 for j in kick_ticks) or (held_from is not None and k >= held_from)
        if k - 9 in kick_ticks:                        # the kick finder confirms a kick 150 ms after it
            kicks.add((k - 9) / FPS)
        kl.update(now, 1.0 / FPS, loud if thump else quiet, kicks, sig)
        seen.append(sig.kick_level)
    return seen, kl, sig, kicks


class TestKickLevelSignal(unittest.TestCase):
    def test_slot_waits_until_the_music_reaches_the_speakers(self):
        seen, _, _, _ = _run(2.0, kick_ticks=(30,))
        self.assertTrue(all(v is None for v in seen[:LEAD - 1]))
        self.assertIsNotNone(seen[LEAD + 2])

    def test_a_kick_comes_out_at_speaker_time_and_falls_back(self):
        seen, _, _, _ = _run(4.0, kick_ticks=(60, 120))
        v = np.array([np.nan if x is None else x for x in seen])
        self.assertEqual(int(np.nanargmax(v[100:160])) + 100, 60 + LEAD)          # the peak lands look-ahead later
        self.assertGreater(v[60 + LEAD], 0.5)
        self.assertLess(v[60 + LEAD + 30], 0.5 * v[60 + LEAD])                     # half a second later, well down

    def test_a_held_low_note_reads_low(self):
        seen, _, _, _ = _run(6.0, kick_ticks=(60,), held_from=180)
        v = np.array([np.nan if x is None else x for x in seen])
        self.assertLess(float(np.nanmean(v[180 + LEAD + 30: 330])), 0.25)

    def test_values_stay_between_zero_and_one(self):
        seen, _, _, _ = _run(6.0, kick_ticks=tuple(range(30, 300, 20)), held_from=200)
        v = [x for x in seen if x is not None]
        self.assertTrue(v)
        self.assertTrue(all(0.0 <= x <= 1.0 for x in v))

    def test_reset_forgets_everything(self):
        _, kl, sig, _ = _run(3.0, kick_ticks=(30, 60))
        kl.reset()
        sig.clear()
        seen, _, _, _ = _run(0.5, kl=kl, sig=sig)
        self.assertTrue(all(v is None for v in seen))

    def test_axiom_02_a_tick_allocates_nothing(self):
        _, kl, sig, kicks = _run(4.0, kick_ticks=tuple(range(30, 240, 30)))   # steady state: the ring is full
        bands = np.full(32, 10.0)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(240, 540):
            kl.update(k / FPS, 1.0 / FPS, bands, kicks, sig)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "KickLevelSignal.py" in s.traceback[0].filename]
        grown = sum(s.size_diff for s in stats if s.size_diff > 0)
        self.assertLess(grown, 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
