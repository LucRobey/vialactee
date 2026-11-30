"""
music/FullnessSignal.py: the `fullness` slot of the truth-mirrored record (contract section 6).

Driven here with scripted band values, so the rules are checked without any audio: the slot waits for the speakers,
sound across all bands reads full, sound in the top bands alone reads sparse, silence reads 0, the input volume does
not matter, a front end without the multi-band filterbank never fills it, and a tick allocates nothing (AXIOM-02).
The audio path is covered by research/tests/test_candidate_fullness_bands.py.
"""
import tracemalloc
import unittest

from music.AudioIngestion import AudioIngestion
from music.FullnessSignal import FullnessSignal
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
        seen.append(record.fullness)
    return seen


class TestFullnessSignal(unittest.TestCase):
    def test_it_waits_until_the_music_reaches_the_speakers_and_writes_only_its_slot(self):
        record = MusicSignals()
        seen = _run(FullnessSignal(_ingestion(20.0), LOOKAHEAD), record, 2.0)
        self.assertTrue(all(v is None for v in seen[:LEAD]))
        self.assertTrue(all(v is not None for v in seen[LEAD:]))
        self.assertEqual([n for n, v in record.as_dict().items() if v is not None], ["fullness"])

    def test_sound_in_every_band_reads_full_and_the_top_bands_alone_read_sparse(self):
        front, record = _ingestion(20.0), MusicSignals()
        signal = FullnessSignal(front, LOOKAHEAD)
        _run(signal, record, 4.0)
        # not 1: with the same value in every band the narrow low octaves are far weaker than the wide high ones
        self.assertGreater(record.fullness, 0.8)
        front.multiband_fft_values[:24] = 0.0
        _run(signal, record, 3.0, first_tick=4 * FPS)
        self.assertTrue(0.0 < record.fullness < 0.5, record.fullness)

    def test_the_input_volume_does_not_change_it(self):
        read = []
        for gain in (1.0, 0.25):
            front, record = _ingestion(20.0 * gain), MusicSignals()
            signal = FullnessSignal(front, 0.0)
            _run(signal, record, 2.0)
            front.multiband_fft_values[:12] = 1.0 * gain
            _run(signal, record, 2.0, first_tick=2 * FPS)
            read.append(record.fullness)
        self.assertTrue(0.0 < read[0] < 1.0, read)
        self.assertAlmostEqual(read[0], read[1], delta=0.1)     # the histogram has 1 dB cells

    def test_without_look_ahead_it_answers_from_the_first_tick(self):
        record = MusicSignals()
        self.assertIsNotNone(_run(FullnessSignal(_ingestion(20.0), 0.0), record, 0.1)[0])

    def test_silence_reads_zero(self):
        record = MusicSignals()
        _run(FullnessSignal(_ingestion(0.0), 0.0), record, 1.0)
        self.assertEqual(record.fullness, 0.0)

    def test_reset_forgets_the_music_waiting_to_be_played(self):
        record = MusicSignals()
        signal = FullnessSignal(_ingestion(20.0), LOOKAHEAD)
        _run(signal, record, 2.0)
        signal.reset()
        record.clear()
        self.assertTrue(all(v is None for v in _run(signal, record, 0.5, first_tick=2 * FPS)))

    def test_a_front_end_without_the_filterbank_never_fills_it(self):
        record = MusicSignals()
        signal = FullnessSignal(object(), 0.0)
        signal.reset()
        self.assertTrue(all(v is None for v in _run(signal, record, 0.2)))

    def test_axiom_02_a_tick_allocates_nothing(self):
        record = MusicSignals()
        signal = FullnessSignal(_ingestion(20.0), LOOKAHEAD)
        _run(signal, record, 3.0)                            # steady state: the delay line is full
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(3 * FPS, 8 * FPS):
            signal.update(k / FPS, 1.0 / FPS, record)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "FullnessSignal.py" in s.traceback[0].filename]
        grown = sum(s.size_diff for s in stats if s.size_diff > 0)
        # a few float objects are swapped for new ones of the same size; an array per tick would be kilobytes
        self.assertLess(grown, 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
