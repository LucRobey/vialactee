"""Candidate VoiceTimbreAudioAnalyzer (run 2026-12-22_voice_timbre): `vocal_level` waits for the speakers and stays in range, a spectrum whose
shape keeps moving reads as a voice and a still one as an instrument, and silence reads 0."""
import types
import unittest

import numpy as np

from research.experiments.models.VoiceTimbreAudioAnalyzer import VoiceTimbre

FPS = 60


def _run(sound, ticks, lookahead=1.0):
    front = types.SimpleNamespace(multiband_fft_values=np.zeros(32))
    record = types.SimpleNamespace(loudness=None, vocal_level=None)
    signal, seen = VoiceTimbre(front, lookahead), []
    for k in range(ticks):
        front.multiband_fft_values[:] = sound(k)
        if k >= lookahead * FPS:
            record.loudness = 0.5
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.vocal_level)
    return seen, signal


def _chord(k):
    return 300.0 * np.exp(-np.arange(32) / 8.0)


def _sung(k):
    return _chord(k) * (1.0 + 0.9 * np.sin(2 * np.pi * (k / 20.0 + np.arange(32) / 6.0)))


class TestVoiceTimbre(unittest.TestCase):
    def test_it_waits_for_the_speakers_and_stays_in_range(self):
        seen, _ = _run(_sung, 300)
        self.assertTrue(all(v is None for v in seen[:60]))
        self.assertTrue(all(0.0 <= v <= 1.0 for v in seen[60:]))

    def test_a_moving_shape_is_a_voice_and_a_still_one_is_not(self):
        self.assertGreater(_run(_sung, 300)[1].gap_db, _run(_chord, 300)[1].gap_db + 10.0)

    def test_silence_reads_zero(self):
        self.assertEqual(_run(lambda k: 0.0, 200)[0][-1], 0.0)


if __name__ == "__main__":
    unittest.main()
