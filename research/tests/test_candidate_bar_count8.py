"""The eight-beat bar count of run 2026-12-04_bar_on_planned_beats (work list M19), promoted into
music/BarPositionSignal.py on 2026-12-05."""
import unittest
from types import SimpleNamespace

import numpy as np


class TestBarCount8(unittest.TestCase):
    def setUp(self):
        from music.BarPositionSignal import BarPositionSignal
        self.bar = BarPositionSignal(5.0)

    def _analyzer(self, effective_bpm, beat_bpm):
        beats = SimpleNamespace(phase_and_bpm=lambda a: (0.5, beat_bpm))
        return SimpleNamespace(_beats=beats, effective_bpm=effective_bpm, dE=None, is_beat=False, signals={},
                               ingestion=SimpleNamespace(multiband_fft_values=None))

    def test_switch_follows_the_tempo_judge(self):
        self.bar.update = lambda *args: None          # only the switch is under test
        cases = ((85.0, 170.0, True), (120.0, 120.0, False), (60.0, 180.0, False), (100.0, 160.0, False))
        for eff, beat, half in cases:
            self.bar.update_from(self._analyzer(eff, beat), 0.0, 1 / 60)
            self.assertEqual(self.bar.half, half, (eff, beat))

    def test_new_count_clears_both_counts(self):
        self.bar._S8[:] = np.arange(8.0)
        self.bar._new_count()
        self.assertTrue(np.all(self.bar._S8 == 0.0))

    def test_move_keeps_the_count_and_allows_a_jump(self):
        from music.BarPositionSignal import BarPositionSignal
        S = np.array([0.0, -9.0, -9.0, -9.0, -9.0, -9.0, -9.0, -9.0])
        BarPositionSignal._move(S, np.zeros(8), 1)
        self.assertEqual(int(np.argmax(S)), 1)
        self.assertTrue(np.all(np.isfinite(S)))

    def test_candidate_class_is_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.BarCount8AudioAnalyzer import BarCount8AudioAnalyzer
        self.assertTrue(issubclass(BarCount8AudioAnalyzer, MultiBandOnsetAudioAnalyzer))


if __name__ == "__main__":
    unittest.main()
