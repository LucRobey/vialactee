"""music/VocalLevelSignal.py, the `vocal_level` slot (contract section 6): waits for the speakers, stays in 0..1, reads near 0 in silence and on a
still chord, is the mean of the two ears, forgets on reset, no array per tick (AXIOM-02). How well it follows a voice is measured on the 20 songs (research/scoreboard)."""
import tracemalloc
import types
import unittest

import numpy as np

from music.FamilyEar import STRICT, FamilyEar
from music.VocalLevelSignal import VocalLevelSignal


def make(lookahead=0.0):
    front = types.SimpleNamespace(multiband_fft_values=np.zeros(32), note_bands=np.zeros(120), bass_powers=np.zeros(11))
    ear = FamilyEar(front)
    return front, ear, VocalLevelSignal(ear, lookahead)


def play(parts, notes, playing=True):
    front, ear, level = parts
    out = []
    for k, x in enumerate(notes):
        record = types.SimpleNamespace(loudness=0.5 if playing else None, vocal_present=None, vocal_level=None)
        front.note_bands[:] = x
        front.multiband_fft_values[:] = x[:32]
        ear.listen(1.0 / 60.0)
        level.update(k / 60.0, 1.0 / 60.0, record)
        out.append(record.vocal_level)
    return out


CHORD = np.where(np.arange(120) % 16 == 0, 80.0, 0.5)


class TestVocalLevelSignal(unittest.TestCase):
    def test_none_until_the_speakers_play(self):
        self.assertEqual(set(play(make(), [CHORD] * 30, playing=False)), {None})
        self.assertIsNone(play(make(1.0), [CHORD] * 30)[-1])

    def test_low_in_silence_and_on_a_still_chord(self):
        for sound in (np.zeros(120), CHORD):
            said = play(make(), [sound] * 600)
            self.assertTrue(all(0.0 <= v <= 1.0 for v in said))
            self.assertLess(np.mean(said[300:]), 0.2)

    def test_it_is_the_mean_of_the_two_ears(self):
        front, ear, _ = make()
        strict = FamilyEar(front, STRICT)
        level, rng, gap = VocalLevelSignal(ear, 0.0, strict), np.random.default_rng(1), 0.0
        for k in range(300):
            record = types.SimpleNamespace(loudness=0.5, vocal_level=None)
            front.multiband_fft_values[:], front.bass_powers[:], front.note_bands[:] = rng.uniform(0, 500, 32), rng.uniform(0, 1e-2, 11), rng.uniform(0, 500, 120)
            ear.listen(1.0 / 60.0)
            strict.listen(1.0 / 60.0)
            level.update(k / 60.0, 1.0 / 60.0, record)
            self.assertEqual(ear.stepped, strict.stepped)
            if level._left == 0 and k > 10:                         # the slide has arrived
                self.assertAlmostEqual(level.level, 0.5 * (ear.voice_level + strict.voice_level))
            gap = max(gap, abs(ear.voice_level - strict.voice_level))
        self.assertGreater(gap, 0.01)                               # two different networks

    def test_reset_forgets(self):
        parts = make()
        rng = np.random.default_rng(1)
        noise = list(rng.random((200, 120)) * 50)
        first = play(parts, noise)
        parts[1].reset()
        parts[2].reset()
        self.assertEqual(play(parts, noise), first)

    def test_no_array_per_tick(self):
        parts = make(1.0)
        play(parts, [CHORD] * 300)
        parts[1].reset()
        parts[2].reset()
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        play(parts, [CHORD] * 300)
        grown = sum(d.size_diff for d in tracemalloc.take_snapshot().compare_to(before, "filename") if "VocalLevelSignal.py" in d.traceback[0].filename)
        tracemalloc.stop()
        self.assertLess(grown, 4096)


if __name__ == "__main__":
    unittest.main()
