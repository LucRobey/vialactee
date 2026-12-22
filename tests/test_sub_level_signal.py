"""
music/SubLevelSignal.py and the `sub_mean_square` of music/AudioIngestion.py: the `band_sub` slot (contract section 6).

Driven with pure tones through the real front end: known levels, only the deep end is heard, the slot waits for the
speakers, a front end without the value never fills it, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import unittest

import numpy as np

from music.AudioIngestion import AudioIngestion
from music.MusicSignals import MusicSignals
from music.SubLevelSignal import SubLevelSignal

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)


def _hear(front, freq, amp=0.3):
    front.process_raw_audio((amp * np.sin(2 * np.pi * freq * np.arange(4096) / 44100.0)).astype(np.float32))


def _run(signal, record, seconds, first_tick=0):
    seen = []
    for k in range(first_tick, first_tick + int(seconds * FPS)):
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.band_sub)
    return seen


def _reads(freq, amp=0.3):
    front, record = AudioIngestion({}), MusicSignals()
    _hear(front, freq, amp)
    _run(SubLevelSignal(front, 0.0), record, 0.1)
    return record.band_sub


class TestSubLevelSignal(unittest.TestCase):
    def test_the_front_end_measures_the_energy_of_a_deep_tone(self):
        front = AudioIngestion({})
        self.assertEqual(front.sub_mean_square, 0.0)
        _hear(front, 40.0, amp=0.3)
        self.assertAlmostEqual(front.sub_mean_square, 0.3 ** 2 / 2, delta=0.001)     # a sine holds half its squared height

    def test_known_levels_and_two_ends(self):
        self.assertAlmostEqual(_reads(40.0), 0.93, delta=0.01)                       # -13.5 dB: (60 - 13.5) / 50
        self.assertAlmostEqual(_reads(40.0) - _reads(40.0, amp=0.03), 0.4, delta=0.01)      # 20 dB lower
        self.assertEqual(_reads(40.0, amp=0.0), 0.0)
        self.assertEqual(_reads(40.0, amp=5.0), 1.0)

    def test_an_ordinary_bass_note_is_not_deep(self):
        self.assertLess(_reads(110.0), 0.05)

    def test_it_waits_until_the_music_reaches_the_speakers_and_writes_only_its_slot(self):
        front, record = AudioIngestion({}), MusicSignals()
        _hear(front, 40.0)
        signal = SubLevelSignal(front, LOOKAHEAD)
        seen = _run(signal, record, 2.0)
        self.assertTrue(all(v is None for v in seen[:LEAD]))
        self.assertTrue(all(v is not None for v in seen[LEAD:]))
        self.assertEqual([n for n, v in record.as_dict().items() if v is not None], ["band_sub"])
        _hear(front, 40.0, amp=0.0)
        self.assertLessEqual(abs(_run(signal, record, 2.0, first_tick=2 * FPS).index(0.0) - LEAD), 1)

    def test_reset_forgets_the_music_waiting_to_be_played(self):
        front, record = AudioIngestion({}), MusicSignals()
        signal = SubLevelSignal(front, LOOKAHEAD)
        _run(signal, record, 2.0)
        signal.reset()
        record.clear()
        self.assertTrue(all(v is None for v in _run(signal, record, 0.5, first_tick=2 * FPS)))

    def test_a_front_end_without_the_value_never_fills_it(self):
        record = MusicSignals()
        self.assertTrue(all(v is None for v in _run(SubLevelSignal(object(), 0.0), record, 0.2)))

    def test_axiom_02_a_tick_allocates_nothing(self):
        front, record = AudioIngestion({}), MusicSignals()
        _hear(front, 40.0)
        signal = SubLevelSignal(front, LOOKAHEAD)
        _run(signal, record, 3.0)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(3 * FPS, 8 * FPS):
            signal.update(k / FPS, 1.0 / FPS, record)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "SubLevelSignal.py" in s.traceback[0].filename]
        self.assertLess(sum(s.size_diff for s in stats if s.size_diff > 0), 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
