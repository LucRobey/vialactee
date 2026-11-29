"""
tests/test_brightness_signal.py
music/BrightnessSignal.py: the `brightness` slot of the truth-mirrored record (contract section 6).

Driven here with scripted band values, so the rules are checked without any audio: the slot waits for the speakers,
low bands read dark and high bands bright, silence leaves it empty, a front end without the multi-band filterbank
never fills it, and a tick allocates nothing (AXIOM-02). The audio path is covered by
research/tests/test_candidate_brightness_bands.py.
"""
import tracemalloc
import unittest

import numpy as np

from music.AudioIngestion import AudioIngestion
from music.BrightnessSignal import BrightnessSignal
from music.MusicSignals import MusicSignals

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)


def _ingestion(*loud_bands, level=500.0):
    front = AudioIngestion({"useMicrophone": False})
    front.multiband_fft_values[:] = 0.0
    for band in loud_bands:
        front.multiband_fft_values[band] = level
    return front


def _run(signal, record, seconds, first_tick=0):
    seen = []
    for k in range(first_tick, first_tick + int(seconds * FPS)):
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.brightness)
    return seen


class TestBrightnessSignal(unittest.TestCase):
    def test_it_waits_until_the_music_reaches_the_speakers_and_writes_only_its_slot(self):
        record = MusicSignals()
        seen = _run(BrightnessSignal(_ingestion(10), LOOKAHEAD), record, 2.0)
        self.assertTrue(all(v is None for v in seen[:LEAD]))
        self.assertTrue(all(v is not None for v in seen[LEAD:]))
        self.assertEqual([n for n, v in record.as_dict().items() if v is not None], ["brightness"])

    def test_a_change_comes_out_lookahead_seconds_after_it_was_heard(self):
        front, record = _ingestion(2), MusicSignals()
        signal = BrightnessSignal(front, LOOKAHEAD)
        _run(signal, record, 2.0)
        low = record.brightness
        front.multiband_fft_values[:] = 0.0
        front.multiband_fft_values[20] = 500.0
        seen = _run(signal, record, 2.0, first_tick=2 * FPS)
        changed = next(k for k, v in enumerate(seen) if v != low)
        self.assertLessEqual(abs(changed - LEAD), 1)

    def test_low_bands_read_dark_high_bands_bright_and_the_scale_has_two_ends(self):
        read = {}
        for name, band in (("lowest", 0), ("low", 4), ("high", 10), ("highest", 28)):      # 97, 498, 1506, 13000 Hz
            record = MusicSignals()
            _run(BrightnessSignal(_ingestion(band), 0.0), record, 0.1)
            read[name] = record.brightness
        self.assertEqual(read["lowest"], 0.0)                # centred under 100 Hz
        self.assertEqual(read["highest"], 1.0)               # centred over 3.2 kHz
        self.assertTrue(0.0 < read["low"] < read["high"] < 1.0, read)

    def test_bands_above_the_top_frequency_do_not_count(self):
        record = MusicSignals()
        _run(BrightnessSignal(_ingestion(31), 0.0), record, 0.1)
        self.assertIsNone(record.brightness)                 # the only sound is above 16 kHz

    def test_silence_leaves_the_slot_empty(self):
        front, record = _ingestion(10), MusicSignals()
        signal = BrightnessSignal(front, 0.0)
        _run(signal, record, 0.1)
        self.assertIsNotNone(record.brightness)
        front.multiband_fft_values[:] = 0.0
        _run(signal, record, 0.1, first_tick=6)
        self.assertIsNone(record.brightness)

    def test_reset_forgets_the_music_waiting_to_be_played(self):
        front, record = _ingestion(10), MusicSignals()
        signal = BrightnessSignal(front, LOOKAHEAD)
        _run(signal, record, 2.0)
        signal.reset()
        record.clear()
        self.assertTrue(all(v is None for v in _run(signal, record, 0.5, first_tick=2 * FPS)))

    def test_a_front_end_without_the_filterbank_never_fills_it(self):
        record = MusicSignals()
        signal = BrightnessSignal(object(), 0.0)
        signal.reset()
        self.assertTrue(all(v is None for v in _run(signal, record, 0.2)))

    def test_axiom_02_a_tick_allocates_nothing(self):
        record = MusicSignals()
        signal = BrightnessSignal(_ingestion(3, 12, 20), LOOKAHEAD)
        _run(signal, record, 3.0)                            # steady state: the delay line is full
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(3 * FPS, 8 * FPS):
            signal.update(k / FPS, 1.0 / FPS, record)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "BrightnessSignal.py" in s.traceback[0].filename]
        grown = sum(s.size_diff for s in stats if s.size_diff > 0)
        # a few float objects are swapped for new ones of the same size; an array per tick would be kilobytes
        self.assertLess(grown, 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
