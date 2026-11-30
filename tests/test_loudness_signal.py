"""
music/LoudnessSignal.py: the `loudness` slot of the truth-mirrored record (contract section 6).

Driven here with scripted band values, so the rules are checked without any audio: the slot waits for the speakers,
ten times the amplitude reads 20 dB higher, silence reads 0, a front end without the multi-band filterbank never
fills it, and a tick allocates nothing (AXIOM-02). The audio path is covered by
research/tests/test_candidate_loudness.py.
"""
import tracemalloc
import unittest

import numpy as np

from music.AudioIngestion import AudioIngestion
from music.LoudnessSignal import HIGH_DB, LOW_DB, LoudnessSignal
from music.MusicSignals import MusicSignals

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)


def _ingestion(level):
    front = AudioIngestion({"useMicrophone": False})
    front.multiband_fft_values[:] = level
    return front


def _run(signal, record, seconds, first_tick=0):
    seen = []
    for k in range(first_tick, first_tick + int(seconds * FPS)):
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.loudness)
    return seen


class TestLoudnessSignal(unittest.TestCase):
    def test_it_waits_until_the_music_reaches_the_speakers_and_writes_only_its_slot(self):
        record = MusicSignals()
        seen = _run(LoudnessSignal(_ingestion(20.0), LOOKAHEAD), record, 2.0)
        self.assertTrue(all(v is None for v in seen[:LEAD]))
        self.assertTrue(all(v is not None for v in seen[LEAD:]))
        self.assertEqual([n for n, v in record.as_dict().items() if v is not None], ["loudness"])

    def test_a_change_comes_out_lookahead_seconds_after_it_was_heard(self):
        front, record = _ingestion(5.0), MusicSignals()
        signal = LoudnessSignal(front, LOOKAHEAD)
        _run(signal, record, 2.0)
        quiet = record.loudness
        front.multiband_fft_values[:] = 50.0
        seen = _run(signal, record, 2.0, first_tick=2 * FPS)
        changed = next(k for k, v in enumerate(seen) if v != quiet)
        self.assertLessEqual(abs(changed - LEAD), 1)

    def test_the_scale_is_fixed_in_decibels_and_has_two_ends(self):
        read = []
        for level in (1e-4, 30.0, 300.0, 1e5):
            record = MusicSignals()
            _run(LoudnessSignal(_ingestion(level), 0.0), record, 0.1)
            read.append(record.loudness)
        self.assertEqual(read[0], 0.0)
        self.assertEqual(read[3], 1.0)
        self.assertTrue(0.0 < read[1] < read[2] < 1.0, read)
        self.assertAlmostEqual(read[2] - read[1], 20.0 / (HIGH_DB - LOW_DB), places=6)

    def test_silence_reads_zero(self):
        record = MusicSignals()
        _run(LoudnessSignal(_ingestion(0.0), 0.0), record, 0.1)
        self.assertEqual(record.loudness, 0.0)

    def test_reset_forgets_the_music_waiting_to_be_played(self):
        record = MusicSignals()
        signal = LoudnessSignal(_ingestion(20.0), LOOKAHEAD)
        _run(signal, record, 2.0)
        signal.reset()
        record.clear()
        self.assertTrue(all(v is None for v in _run(signal, record, 0.5, first_tick=2 * FPS)))

    def test_a_front_end_without_the_filterbank_never_fills_it(self):
        record = MusicSignals()
        signal = LoudnessSignal(object(), 0.0)
        signal.reset()
        self.assertTrue(all(v is None for v in _run(signal, record, 0.2)))

    def test_axiom_02_a_tick_allocates_nothing(self):
        record = MusicSignals()
        signal = LoudnessSignal(_ingestion(20.0), LOOKAHEAD)
        _run(signal, record, 3.0)                            # steady state: the delay line is full
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(3 * FPS, 8 * FPS):
            signal.update(k / FPS, 1.0 / FPS, record)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "LoudnessSignal.py" in s.traceback[0].filename]
        grown = sum(s.size_diff for s in stats if s.size_diff > 0)
        # a few float objects are swapped for new ones of the same size; an array per tick would be kilobytes
        self.assertLess(grown, 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
