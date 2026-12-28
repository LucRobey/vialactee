"""Candidate `vocal_level` (run 2026-12-28_vocal_level_net): waits for the speakers, stays in 0..1, reads near 0 in silence and on a still chord, forgets on
reset. And its grading: a song with almost no singing is not graded."""
import types
import unittest

import numpy as np

from music.VocalPresentSignal import VocalPresentSignal
from research.experiments.models.VocalLevelNetAudioAnalyzer import VocalLevel
from research.scoreboard.scoreboard import SPEC, grade_signal


def make(lookahead=0.0):
    front = types.SimpleNamespace(multiband_fft_values=np.zeros(32), note_bands=np.zeros(120))
    voice = VocalPresentSignal(front, lookahead)
    return front, voice, VocalLevel(voice, lookahead)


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


class TestVocalLevel(unittest.TestCase):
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


class TestVocalLevelGrading(unittest.TestCase):
    def test_a_song_with_almost_no_singing_is_not_graded(self):
        sig = next(s for s in SPEC["signals"] if s["name"] == "vocal_level")
        curve = np.sin(np.arange(2000) / 30.0) * 20 - 30
        curves = {"loud_db": np.zeros(2000), "stem_vocals_db": curve, "vocals_agree": np.ones(2000)}
        for seconds, graded in ((50.0, True), (10.0, False)):
            truth = {"beats": [], "regions": {"vocal_present": [{"start": 0.0, "end": seconds, "level": "M1"}]}}
            self.assertEqual(np.isfinite(grade_signal(sig, np.repeat(curve, 3), truth, curves, 60.0)["checked"]), graded)


if __name__ == "__main__":
    unittest.main()
