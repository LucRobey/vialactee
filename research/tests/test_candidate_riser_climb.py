"""Candidate `riser` (run 2026-12-28_riser_climb): a steady climb, not a jump, a still sound or a fall. And its truth and grading: four measurements must
agree, whole climbs are counted, an answer where they disagree is neither right nor wrong."""
import types
import unittest

import numpy as np

from music.BandKickSignals import band_centres_hz
from research.experiments.models.RiserClimbAudioAnalyzer import Riser
from research.scoreboard import grade
from research.truth import risers

CENTRES = band_centres_hz(32)


def play(octaves, lookahead=0.0, signal=None):
    """`octaves`: where a narrow sound stands above 500 Hz, tick by tick."""
    ingestion = types.SimpleNamespace(multiband_fft_values=np.zeros(32))
    signal = signal or Riser(ingestion, lookahead)
    out = []
    for i, up in enumerate(octaves):
        signal.ingestion.multiband_fft_values[:] = np.exp(-0.5 * ((np.log2(CENTRES / 500.0) - up) / 0.4) ** 2)
        record = types.SimpleNamespace(loudness=0.5 if i / 60.0 >= lookahead else None, riser=None)
        signal.update(i / 60.0, 1.0 / 60.0, record)
        out.append(record.riser)
    return out


class TestRiser(unittest.TestCase):
    def test_a_climb_and_nothing_else(self):
        still, climb = np.zeros(300), np.linspace(0.0, 2.0, 360)
        self.assertTrue(play(np.r_[still, climb])[-1])
        self.assertFalse(any(play(np.r_[still, still, still])))
        self.assertFalse(any(play(np.r_[still + 2.0, 2.0 - climb])))
        self.assertFalse(play(np.r_[still, still + 2.0])[-1])

    def test_none_until_the_speakers_play_and_silence_is_safe(self):
        said = play(np.zeros(400), lookahead=5.0)
        self.assertEqual((said[100], said[-1]), (None, False))
        signal = Riser(types.SimpleNamespace(multiband_fft_values=np.zeros(32)), 0.0)
        for i in range(600):
            signal.update(i / 60.0, 1.0 / 60.0, types.SimpleNamespace(loudness=0.0, riser=None))
        self.assertFalse(signal.on)

    def test_reset_forgets(self):
        x = np.r_[np.zeros(300), np.linspace(0.0, 2.0, 360)]
        signal = Riser(types.SimpleNamespace(multiband_fft_values=np.zeros(32)), 0.0)
        first = play(x, signal=signal)
        signal.reset()
        self.assertEqual(play(x, signal=signal), first)


class TestRiserTruth(unittest.TestCase):
    def test_the_four_must_agree(self):
        up, flat, loud = np.r_[np.full(200, 10.0), np.linspace(10.0, 12.0, 120), np.full(200, 12.0)], np.full(520, 10.0), np.zeros(520)
        sure = [r for r in risers.risers([(up, up, loud), (up, up, loud)]) if r["level"] == "M2"]
        self.assertEqual(len(sure), 1)
        self.assertTrue(sure[0]["start"] < 12.0 and sure[0]["end"] > 14.0)
        lane = risers.risers([(up, up, loud), (up, flat, loud)])
        self.assertEqual({r["level"] for r in lane}, {"W"})

    def test_whole_climbs_are_counted(self):
        lane = [{"start": 10.0, "end": 15.0, "level": "M2"}, {"start": 30.0, "end": 35.0, "level": "M2"}, {"start": 50.0, "end": 55.0, "level": "W"}]
        est = np.zeros(6000, dtype=bool)
        for a, b in ((13, 15), (52, 53), (80, 81)):                  # found, not graded, false alarm
            est[a * 60:b * 60] = True
        score = grade.climb_score(est, lane, 60.0)
        self.assertEqual((score["n_found"], score["n_truth"], score["n_false"]), (1, 2, 1))
        self.assertAlmostEqual(score["f1"], 0.5)
        self.assertTrue(np.isnan(grade.climb_score(est, lane[2:], 60.0)["f1"]))


if __name__ == "__main__":
    unittest.main()
