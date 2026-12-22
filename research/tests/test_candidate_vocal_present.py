"""Candidate VocalPresentAudioAnalyzer (run 2026-12-22_vocal_present_net): waits for the speakers, answers yes or no, stays off in silence and on
a still chord, does not depend on the volume, and survives a bad frame."""
import types
import unittest

import numpy as np

from research.experiments.models.VocalPresentAudioAnalyzer import VocalPresent

FPS = 60


def _run(sound, ticks, lookahead=1.0):
    front = types.SimpleNamespace(multiband_fft_values=np.zeros(32))
    record = types.SimpleNamespace(loudness=None, vocal_present=None)
    signal, seen, scores = VocalPresent(front, lookahead), [], []
    for k in range(ticks):
        front.multiband_fft_values[:] = sound(k)
        if k >= lookahead * FPS:
            record.loudness = 0.5
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.vocal_present)
        scores.append(signal.score)
    return seen, np.array(scores)


def _chord(k):
    return 3000.0 * np.exp(-np.arange(32) / 8.0)


class TestVocalPresent(unittest.TestCase):
    def test_waits_for_the_speakers_then_answers_yes_or_no(self):
        seen, _ = _run(_chord, 200)
        self.assertTrue(all(v is None for v in seen[:60]))
        self.assertTrue(all(isinstance(v, bool) for v in seen[60:]))

    def test_off_in_silence_and_on_a_still_chord(self):
        self.assertNotIn(True, _run(lambda k: 0.0, 600)[0])
        self.assertNotIn(True, _run(_chord, 600)[0])

    def test_the_volume_does_not_matter(self):
        noise = np.random.default_rng(0).random((600, 32)) * 3000.0 + 1000.0
        self.assertLess(np.abs(_run(lambda k: noise[k], 600)[1] - _run(lambda k: noise[k] / 4.0, 600)[1]).max(), 0.5)

    def test_a_bad_frame_leaves_no_trace(self):
        _, scores = _run(lambda k: np.nan if k == 100 else _chord(k), 300)
        self.assertTrue(np.isfinite(scores).all())


if __name__ == "__main__":
    unittest.main()
