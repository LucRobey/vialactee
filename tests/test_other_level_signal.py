"""
music/OtherLevelSignal.py: the `other_level` slot (contract section 6).

A held chord counts and a short thump does not, notes outside the middle bands are not heard, a spectrum whose shape
keeps moving counts less than a still one, the slot waits for the speakers and is on time, a bad frame leaves no trace,
and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import types
import unittest

import numpy as np

from music.AudioIngestion import AudioIngestion
from music.MusicSignals import MusicSignals
from music.OtherLevelSignal import OtherLevelSignal

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)
CHORD = 3000.0 * np.exp(-np.arange(32) / 8.0)


def _run(sound, ticks, lookahead=0.0, signal=None, record=None, first_tick=0):
    """sound(tick) gives the 32 bands; loudness is there once the speakers play, as in the analyzer."""
    record = record or MusicSignals()
    signal = signal or OtherLevelSignal(types.SimpleNamespace(multiband_fft_values=np.zeros(32)), lookahead)
    seen = []
    for k in range(first_tick, first_tick + ticks):
        signal.ingestion.multiband_fft_values[:] = sound(k)
        if k >= lookahead * FPS:
            record.loudness = 0.5
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.other_level)
    return seen, signal, record


class TestOtherLevelSignal(unittest.TestCase):
    def test_a_held_chord_counts_and_silence_reads_zero(self):
        self.assertGreater(_run(lambda k: CHORD, 120)[0][-1], 0.8)
        self.assertEqual(_run(lambda k: 0.0, 120)[0][-1], 0.0)

    def test_only_the_middle_bands_are_heard(self):
        low, high = np.zeros(32), np.zeros(32)
        low[:2], high[12:] = 3000.0, 3000.0
        self.assertEqual(_run(lambda k: low, 120)[0][-1], 0.0)
        self.assertEqual(_run(lambda k: high, 120)[0][-1], 0.0)

    def test_a_thump_shorter_than_the_hold_is_not_heard(self):
        self.assertEqual(max(_run(lambda k: CHORD if 30 <= k < 38 else 0.0, 90)[0]), 0.0)

    def test_a_moving_shape_is_taken_for_a_voice(self):
        def sung(k):
            return CHORD * (1.0 + 0.9 * np.sin(2 * np.pi * (k / 20.0 + np.arange(32) / 6.0)))
        moving, still = _run(sung, 300)[1].gap_db, _run(lambda k: CHORD, 300)[1].gap_db
        self.assertGreater(moving, still + 10.0)

    def test_it_waits_for_the_speakers_and_is_on_time(self):
        seen, _, record = _run(lambda k: CHORD if k >= FPS else np.zeros(32), 4 * FPS, LOOKAHEAD)
        self.assertTrue(all(v is None for v in seen[:LEAD]))
        self.assertTrue(all(v is not None for v in seen[LEAD:]))
        self.assertEqual([n for n, v in record.as_dict().items() if v is not None], ["other_level", "loudness"])
        half = next(k for k, v in enumerate(seen) if v is not None and v > 0.5 * seen[-1])
        self.assertLessEqual(abs(half - (FPS + LEAD)), 6)

    def test_reset_forgets_the_music_waiting_to_be_played(self):
        _, signal, record = _run(lambda k: CHORD, 2 * FPS, LOOKAHEAD)
        signal.reset()
        record.clear()
        seen, _, _ = _run(lambda k: CHORD, 30, LOOKAHEAD, signal, record, first_tick=2 * FPS)
        self.assertTrue(all(v is None for v in seen))

    def test_the_real_front_end_feeds_it(self):
        front, record = AudioIngestion({}), MusicSignals()
        signal = OtherLevelSignal(front, 0.0)
        record.loudness = 0.5
        for k in range(60):
            front.process_raw_audio((0.3 * np.sin(2 * np.pi * 400.0 * np.arange(4096) / 44100.0)).astype(np.float32))
            signal.update(k / FPS, 1.0 / FPS, record)
        self.assertGreater(record.other_level, 0.5)

    def test_without_a_front_end_it_is_never_filled(self):
        record, signal = MusicSignals(), OtherLevelSignal(None, 0.0)
        record.loudness = 0.5
        signal.update(0.0, 1.0 / FPS, record)
        self.assertIsNone(record.other_level)

    def test_axiom_02_a_tick_allocates_nothing(self):
        _, signal, record = _run(lambda k: CHORD, 3 * FPS, LOOKAHEAD)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(3 * FPS, 8 * FPS):
            signal.update(k / FPS, 1.0 / FPS, record)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "OtherLevelSignal.py" in s.traceback[0].filename]
        self.assertLess(sum(s.size_diff for s in stats if s.size_diff > 0), 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
