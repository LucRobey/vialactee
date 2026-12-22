"""
music/BassLevelSignal.py and the `bass_powers` of music/AudioIngestion.py: the `bass_level` slot (contract section 6).

Driven through the real front end: known levels, a held note counts and a short thump does not, notes outside the bass
are not heard, the slot waits for the speakers and is on time, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import unittest

import numpy as np

from music.AudioIngestion import AudioIngestion
from music.BassLevelSignal import BassLevelSignal
from music.MusicSignals import MusicSignals

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)


def _hear(front, freq, amp=0.3):
    front.process_raw_audio((amp * np.sin(2 * np.pi * freq * np.arange(4096) / 44100.0)).astype(np.float32))


def _run(front, signal, record, ticks, sound, first_tick=0, lead=LEAD):
    """sound(tick) gives (frequency, height); loudness is there once the speakers play, as in the analyzer."""
    seen = []
    for k in range(first_tick, first_tick + ticks):
        _hear(front, *sound(k))
        if k >= lead:
            record.loudness = 0.5
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.bass_level)
    return seen


def _reads(freq, amp=0.3):
    front, record = AudioIngestion({}), MusicSignals()
    return _run(front, BassLevelSignal(front, 0.0), record, FPS, lambda k: (freq, amp), lead=0)[-1]


class TestBassLevelSignal(unittest.TestCase):
    def test_the_front_end_keeps_the_power_of_the_bass_notes(self):
        front = AudioIngestion({})
        kept = front.bass_powers
        self.assertEqual((len(kept), float(kept.sum())), (11, 0.0))
        _hear(front, 100.0, amp=0.3)
        self.assertIs(front.bass_powers, kept)                                   # filled in place
        self.assertAlmostEqual(float(kept.sum()), 0.3 ** 2 / 2, delta=0.001)     # a sine holds half its squared height

    def test_known_levels_and_two_ends(self):
        self.assertAlmostEqual(_reads(100.0), 0.923, delta=0.01)                 # -13.5 dB: (55 - 13.5) / 45
        self.assertAlmostEqual(_reads(100.0) - _reads(100.0, amp=0.03), 20 / 45, delta=0.01)
        self.assertEqual(_reads(100.0, amp=0.0), 0.0)
        self.assertAlmostEqual(_reads(100.0, amp=5.0), 1.0, delta=0.001)

    def test_a_high_note_is_not_bass(self):
        self.assertLess(_reads(400.0), 0.05)

    def test_a_thump_shorter_than_the_hold_is_not_heard(self):
        front, record = AudioIngestion({}), MusicSignals()
        seen = _run(front, BassLevelSignal(front, 0.0), record, 60, lambda k: (100.0, 0.3 if 30 <= k < 33 else 0.0), lead=0)
        self.assertEqual(max(seen), 0.0)

    def test_it_waits_for_the_speakers_and_is_on_time(self):
        front, record = AudioIngestion({}), MusicSignals()
        signal = BassLevelSignal(front, LOOKAHEAD)
        seen = _run(front, signal, record, 4 * FPS, lambda k: (100.0, 0.3 if k >= FPS else 0.0))
        self.assertTrue(all(v is None for v in seen[:LEAD]))
        self.assertTrue(all(v is not None for v in seen[LEAD:]))
        self.assertEqual([n for n, v in record.as_dict().items() if v is not None], ["bass_level", "loudness"])
        half = next(k for k, v in enumerate(seen) if v is not None and v > 0.46)
        self.assertLessEqual(abs(half - (FPS + LEAD)), 3)                        # half way up when the note is played

    def test_reset_forgets_the_music_waiting_to_be_played(self):
        front, record = AudioIngestion({}), MusicSignals()
        signal = BassLevelSignal(front, LOOKAHEAD)
        _run(front, signal, record, 2 * FPS, lambda k: (100.0, 0.3))
        signal.reset()
        record.clear()
        self.assertTrue(all(v is None for v in _run(front, signal, record, 30, lambda k: (100.0, 0.3), first_tick=2 * FPS)))

    def test_a_front_end_without_the_powers_never_fills_it(self):
        record, signal = MusicSignals(), BassLevelSignal(object(), 0.0)
        record.loudness = 0.5
        signal.update(0.0, 1.0 / FPS, record)
        self.assertIsNone(record.bass_level)

    def test_axiom_02_a_tick_allocates_nothing(self):
        front, record = AudioIngestion({}), MusicSignals()
        signal = BassLevelSignal(front, LOOKAHEAD)
        _run(front, signal, record, 3 * FPS, lambda k: (100.0, 0.3))
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(3 * FPS, 8 * FPS):
            signal.update(k / FPS, 1.0 / FPS, record)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "BassLevelSignal.py" in s.traceback[0].filename]
        self.assertLess(sum(s.size_diff for s in stats if s.size_diff > 0), 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
