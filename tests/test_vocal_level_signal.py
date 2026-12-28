"""music/VocalLevelSignal.py, the `vocal_level` slot (contract section 6): waits for the speakers, stays in 0..1, reads near 0 in silence and on a
still chord, forgets on reset, no array per tick (AXIOM-02). How well it follows a voice is measured on the 20 songs (research/scoreboard)."""
import tracemalloc
import types
import unittest

import numpy as np

from music.VocalLevelSignal import VocalLevelSignal
from music.VocalPresentSignal import VocalPresentSignal


def make(lookahead=0.0):
    front = types.SimpleNamespace(multiband_fft_values=np.zeros(32), note_bands=np.zeros(120))
    voice = VocalPresentSignal(front, lookahead)
    return front, voice, VocalLevelSignal(voice, lookahead)


def play(parts, notes, playing=True):
    front, voice, level = parts
    out = []
    for k, x in enumerate(notes):
        record = types.SimpleNamespace(loudness=0.5 if playing else None, vocal_present=None, vocal_level=None)
        front.note_bands[:] = x
        front.multiband_fft_values[:] = x[:32]
        voice.update(k / 60.0, 1.0 / 60.0, record)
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
