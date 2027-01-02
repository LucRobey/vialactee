"""music/RiserSignal.py, the `riser` slot (contract section 6): a steady climb, not a jump, a still sound or a fall; None until the speakers
play, forgets on reset, no array per tick (AXIOM-02). How often it is right is measured on the 20 songs (research/scoreboard)."""
import tracemalloc
import types
import unittest

import numpy as np

from music.BandKickSignals import band_centres_hz
from music.RiserSignal import RiserSignal

CENTRES = band_centres_hz(32)


def play(octaves, lookahead=0.0, signal=None):
    """`octaves`: where a narrow sound stands above 500 Hz, tick by tick."""
    ingestion = types.SimpleNamespace(multiband_fft_values=np.zeros(32))
    signal = signal or RiserSignal(ingestion, lookahead)
    out = []
    for i, up in enumerate(octaves):
        signal.ingestion.multiband_fft_values[:] = np.exp(-0.5 * ((np.log2(CENTRES / 500.0) - up) / 0.4) ** 2)
        record = types.SimpleNamespace(loudness=0.5 if i / 60.0 >= lookahead else None, riser=None)
        signal.update(i / 60.0, 1.0 / 60.0, record)
        out.append(record.riser)
    return out


class TestRiserSignal(unittest.TestCase):
    def test_a_climb_and_nothing_else(self):
        still, climb = np.zeros(300), np.linspace(0.0, 2.0, 360)
        self.assertTrue(play(np.r_[still, climb])[-1])
        self.assertFalse(any(play(np.r_[still, still, still])))
        self.assertFalse(any(play(np.r_[still + 2.0, 2.0 - climb])))
        self.assertFalse(play(np.r_[still, still + 2.0])[-1])

    def test_none_until_the_speakers_play_and_silence_is_safe(self):
        said = play(np.zeros(400), lookahead=5.0)
        self.assertEqual((said[100], said[-1]), (None, False))
        signal = RiserSignal(types.SimpleNamespace(multiband_fft_values=np.zeros(32)), 0.0)
        for i in range(600):
            signal.update(i / 60.0, 1.0 / 60.0, types.SimpleNamespace(loudness=0.0, riser=None))
        self.assertFalse(signal.on)

    def test_reset_forgets(self):
        x = np.r_[np.zeros(300), np.linspace(0.0, 2.0, 360)]
        signal = RiserSignal(types.SimpleNamespace(multiband_fft_values=np.zeros(32)), 0.0)
        first = play(x, signal=signal)
        signal.reset()
        self.assertEqual(play(x, signal=signal), first)

    def test_no_array_per_tick(self):
        signal = RiserSignal(types.SimpleNamespace(multiband_fft_values=np.zeros(32)), 1.0)
        play(np.zeros(300), signal=signal)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        play(np.zeros(600), signal=signal)
        grown = sum(d.size_diff for d in tracemalloc.take_snapshot().compare_to(before, "filename") if "RiserSignal.py" in d.traceback[0].filename)
        tracemalloc.stop()
        self.assertLess(grown, 4096)


if __name__ == "__main__":
    unittest.main()
