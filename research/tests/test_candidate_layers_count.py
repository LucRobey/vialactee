"""Candidate `other_present` and `layers` (run 2026-12-28_layers_count): the limits, the count, None until the speakers play, forgets on reset. And the
grading of `layers`: the count of the four lanes, checked only while two tools agree on all four."""
import types
import unittest

import numpy as np

from research.experiments.models.LayersCountAudioAnalyzer import OFF, ON, Layers
from research.scoreboard.scoreboard import SPEC, grade_signal


def play(signal, levels, lookahead=0.0, drums=True, bass=True, vocal=False):
    out = []
    for i, level in enumerate(levels):
        now = i / 60.0
        record = types.SimpleNamespace(loudness=0.5 if now >= lookahead else None, drums_present=drums, bass_present=bass, vocal_present=vocal,
                                       other_present=None, layers=None)
        signal.update(now, 1.0 / 60.0, level, record)
        out.append((record.other_present, record.layers))
    return out


class TestLayers(unittest.TestCase):
    def test_the_limits_and_the_count(self):
        between = 0.5 * (ON + OFF)
        said = play(Layers(0.0), [0.0] * 120 + [0.9] * 120 + [between] * 120 + [0.0] * 120)
        self.assertEqual([said[k] for k in (119, 239, 359, 479)], [(False, 2), (True, 3), (True, 3), (False, 2)])
        self.assertEqual(play(Layers(0.0), [between] * 120)[-1], (False, 2))

    def test_none_until_the_speakers_play_or_a_family_is_unknown(self):
        said = play(Layers(1.0), [0.9] * 180, lookahead=1.0)
        self.assertEqual(said[50], (None, None))
        self.assertEqual(said[-1], (True, 3))
        self.assertEqual(play(Layers(0.0), [0.9] * 120, vocal=None)[-1], (True, None))

    def test_reset_forgets(self):
        signal = Layers(0.0)
        first = play(signal, [0.9] * 90)
        signal.reset()
        self.assertEqual(play(signal, [0.9] * 90), first)


class TestLayersGrading(unittest.TestCase):
    SIG = next(s for s in SPEC["signals"] if s["name"] == "layers")

    def graded(self, second_bass):
        n = 1200                                                     # 60 s: the drums, then drums and bass from 30 s on
        on, off = np.full(n, -10.0), np.full(n, -90.0)
        bass = np.r_[off[:600], on[600:]]
        curves = {"loud_db": np.zeros(n) - 5.0, "layers": np.zeros(n)}
        for family, db in (("drums", on), ("bass", bass), ("vocals", off), ("other", off)):
            curves[f"stem_{family}_db"] = curves[f"stem_{family}_db_2"] = db
        curves["stem_bass_db_2"] = second_bass(bass, off)
        whole, half = [{"start": 0.0, "end": 60.0, "level": "M1"}], [{"start": 30.0, "end": 60.0, "level": "M1"}]
        truth = {"beats": [], "regions": {"drums_present": whole, "kick_present": whole, "bass_present": half}}
        return grade_signal(self.SIG, np.ones(3600), truth, curves, 60.0)

    def test_the_count_of_the_lanes_where_two_tools_agree(self):
        both = self.graded(lambda bass, off: bass)
        self.assertAlmostEqual(both["checked"], 0.5, delta=0.02)
        self.assertAlmostEqual(both["detail"]["within_one"], 1.0)
        first_half_only = self.graded(lambda bass, off: off)         # the second tool never hears the bass
        self.assertAlmostEqual(first_half_only["checked"], 1.0, delta=0.02)
        self.assertAlmostEqual(first_half_only["all"], 0.5, delta=0.02)


if __name__ == "__main__":
    unittest.main()
