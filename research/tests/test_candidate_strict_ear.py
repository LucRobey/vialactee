"""StrictEarAudioAnalyzer (run 2026-12-29_strict_ear): the level is the mean of the two ears, both heard once per tick, and a clean reset."""
import types
import unittest

import numpy as np

from music.FamilyEar import FamilyEar
from research.experiments.models.StrictEarAudioAnalyzer import StrictVocalLevel


def _hear(front, ear, level, ticks=300):
    rng, record, out = np.random.default_rng(1), types.SimpleNamespace(loudness=0.5, vocal_level=None), []
    for k in range(ticks):
        front.multiband_fft_values, front.bass_powers, front.note_bands = rng.uniform(0, 500, 32), rng.uniform(0, 1e-2, 11), rng.uniform(0, 500, 120)
        ear.listen(1 / 60)
        level.update(k / 60, 1 / 60, record)
        assert ear.stepped == level.strict.stepped
        out.append((ear.voice_level, min(1.0, max(0.0, float(level.strict.out[4]))), level.strict.voice_level, record.vocal_level))
    return np.array(out, float)


class TestStrictEar(unittest.TestCase):
    def test_mean_of_the_two_and_clean_reset(self):
        front = types.SimpleNamespace(multiband_fft_values=np.zeros(32), bass_powers=np.zeros(11), note_bands=np.zeros(120))
        ear = FamilyEar(front)
        level = StrictVocalLevel(front, ear, 0.0)
        first = _hear(front, ear, level)
        np.testing.assert_allclose(first[:, 2], first[:, :2].mean(1))
        self.assertTrue(((first >= 0) & (first <= 1)).all())
        ear.reset()
        level.reset()
        np.testing.assert_array_equal(first, _hear(front, ear, level))


if __name__ == "__main__":
    unittest.main()
