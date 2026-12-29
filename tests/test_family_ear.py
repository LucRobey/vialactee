"""music/FamilyEar.py: 20 answers a second, a clean reset, a bad frame skipped, silent without its inputs. How well it hears is measured on the 20 songs
(research/scoreboard)."""
import types
import unittest

import numpy as np

from music.FamilyEar import FamilyEar


def _front(rng):
    return types.SimpleNamespace(multiband_fft_values=rng.uniform(0, 500, 32), bass_powers=rng.uniform(0, 1e-2, 11), note_bands=rng.uniform(0, 500, 120))


class TestFamilyEar(unittest.TestCase):
    def _hear(self, ear, seed=1, ticks=300):
        rng, out = np.random.default_rng(seed), []
        for _ in range(ticks):
            f = _front(rng)
            ear.ingestion.__dict__.update(f.__dict__)
            ear.listen(1 / 60)
            out.append(ear.out.copy())
        return np.array(out)

    def test_twenty_answers_a_second(self):
        out = self._hear(FamilyEar(_front(np.random.default_rng(0))))
        self.assertEqual(int((np.abs(np.diff(out, axis=0)).max(1) > 0).sum()), 100)
        self.assertTrue(np.isfinite(out).all())

    def test_reset_forgets_everything(self):
        ear = FamilyEar(_front(np.random.default_rng(0)))
        first = self._hear(ear)
        ear.reset()
        np.testing.assert_array_equal(first, self._hear(ear))

    def test_a_bad_frame_is_skipped(self):
        ear = FamilyEar(_front(np.random.default_rng(0)))
        ear.ingestion.note_bands = np.full(120, np.nan)
        ear.listen(1 / 60)
        self.assertEqual(ear._ticks, 0)

    def test_silent_without_its_inputs(self):
        ear = FamilyEar(types.SimpleNamespace(multiband_fft_values=np.zeros(16)))
        ear.listen(1 / 60)
        self.assertEqual((ear.available, ear.bass, ear.voice_level), (False, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
