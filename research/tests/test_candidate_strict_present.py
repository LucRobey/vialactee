"""StrictPresentAudioAnalyzer (run 2026-12-29_strict_present): the vote of the ears, its two limits, None before the speakers play, a clean reset."""
import types
import unittest

import numpy as np

from music.FamilyEar import STRICT, FamilyEar
from research.experiments.models.StrictPresentAudioAnalyzer import OFF, ON, PresentWithEars


def _make(lookahead=0.0):
    front = types.SimpleNamespace(multiband_fft_values=np.zeros(32), bass_powers=np.zeros(11), note_bands=np.zeros(120))
    ear, strict = FamilyEar(front), FamilyEar(front, STRICT)
    return front, ear, strict, PresentWithEars(front, lookahead, ear, strict)


def _hear(parts, ticks=600, playing=True):
    front, ear, strict, present = parts
    rng, out = np.random.default_rng(1), []
    for k in range(ticks):
        record = types.SimpleNamespace(loudness=0.5 if playing else None, vocal_present=None)
        loud = 500 * (k // 60 % 2) + 1
        front.multiband_fft_values, front.bass_powers, front.note_bands = rng.uniform(0, loud, 32), rng.uniform(0, 1e-2, 11), rng.uniform(0, loud, 120)
        ear.listen(1 / 60)
        strict.listen(1 / 60)
        before = present.on
        present.update(k / 60, 1 / 60, record)
        assert present.stepped == ear.stepped == strict.stepped
        if present.stepped:
            level = 0.5 * (ear.voice_level + strict.voice_level)
            vote = (2 * present.score + strict.out[1] + 10 * (level - 0.3)) / 3
            assert present.on == (vote > (OFF if before else ON))
        out.append(record.vocal_present)
    return out


class TestStrictPresent(unittest.TestCase):
    def test_vote_and_clean_reset(self):
        parts = _make()
        first = _hear(parts)
        self.assertTrue(set(first) <= {True, False})
        for part in parts[1:]:
            part.reset()
        self.assertEqual(first, _hear(parts))

    def test_none_until_the_speakers_play(self):
        self.assertEqual(set(_hear(_make(), playing=False)), {None})
        self.assertIsNone(_hear(_make(2.0), ticks=60)[-1])


if __name__ == "__main__":
    unittest.main()
