"""
music/DrumsLevelSignal.py: the `drums_level` slot of the truth-mirrored record (contract section 6).

Driven with scripted band values: hits are heard and a held sound is not, the level falls at the stated speed, low
bands count more, the slot waits for the speakers, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import types
import unittest

import numpy as np

from music.DrumsLevelSignal import FALL_DB_S, HIGH_DB, LOW_DB, DrumsLevelSignal
from music.MusicSignals import MusicSignals

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)


def _run(level_at, seconds=3.0, lookahead=0.0, signal=None, record=None, first_tick=0, low=0, high=32):
    if signal is None:
        signal = DrumsLevelSignal(types.SimpleNamespace(multiband_fft_values=np.zeros(32)), lookahead)
    record = MusicSignals() if record is None else record
    seen = []
    for k in range(first_tick, first_tick + int(seconds * FPS)):
        signal.ingestion.multiband_fft_values[low:high] = level_at(k)
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.drums_level)
    return seen, record, signal


def _hits(k):
    return 1000.0 if k % 30 < 4 else 10.0


class TestDrumsLevelSignal(unittest.TestCase):
    def test_hits_are_heard_and_a_held_sound_is_not(self):
        hits, _, _ = _run(_hits)
        self.assertGreater(max(hits[60:]), 0.7)
        held, _, _ = _run(lambda k: 1000.0)
        self.assertEqual(held[-1], 0.0)

    def test_it_falls_at_the_stated_speed(self):
        seen, _, _ = _run(lambda k: 500.0 if k == 60 else 0.0, seconds=1.5)
        self.assertEqual(int(np.argmax(seen)), 60)
        self.assertTrue(0.3 < seen[60] < 1.0)
        self.assertAlmostEqual(seen[60] - seen[66], FALL_DB_S * 0.1 / (HIGH_DB - LOW_DB), places=6)

    def test_low_bands_count_more(self):
        low, _, _ = _run(lambda k: _hits(k), low=0, high=4)
        high, _, _ = _run(lambda k: _hits(k), low=28, high=32)
        self.assertGreater(max(low[60:]), max(high[60:]) + 0.1)

    def test_it_waits_until_the_music_reaches_the_speakers_and_writes_only_its_slot(self):
        seen, record, _ = _run(lambda k: 1000.0 if k == 30 else 0.0, seconds=2.0, lookahead=LOOKAHEAD)
        self.assertTrue(all(v is None for v in seen[:LEAD]))
        self.assertTrue(all(0.0 <= v <= 1.0 for v in seen[LEAD:]))
        self.assertLessEqual(abs(int(np.argmax(seen[LEAD:])) - 30), 1)
        self.assertEqual([n for n, v in record.as_dict().items() if v is not None], ["drums_level"])

    def test_reset_forgets_the_music_waiting_to_be_played(self):
        _, record, signal = _run(_hits, lookahead=LOOKAHEAD)
        signal.reset()
        record.clear()
        seen, _, _ = _run(_hits, 0.5, signal=signal, record=record, first_tick=3 * FPS)
        self.assertTrue(all(v is None for v in seen))

    def test_a_front_end_without_the_bands_never_fills_it(self):
        record, signal = MusicSignals(), DrumsLevelSignal(object(), 0.0)
        signal.update(0.0, 1.0 / FPS, record)
        self.assertIsNone(record.drums_level)

    def test_axiom_02_a_tick_allocates_nothing(self):
        _, record, signal = _run(_hits, lookahead=LOOKAHEAD)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(3 * FPS, 8 * FPS):
            signal.ingestion.multiband_fft_values[:] = _hits(k)
            signal.update(k / FPS, 1.0 / FPS, record)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "DrumsLevelSignal.py" in s.traceback[0].filename]
        self.assertLess(sum(s.size_diff for s in stats if s.size_diff > 0), 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
