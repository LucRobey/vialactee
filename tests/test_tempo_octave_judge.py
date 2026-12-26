"""Tests for music/TempoOctaveJudge.py: the main analyzer reports half of a fast tempo when half fits nearly as well.

Promoted from run research/scoreboard/runs/2026-12-04_octave_backbeat (work list M08, owner approved 2026-12-04)."""
import tracemalloc
import unittest

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.TempoOctaveJudge import FPS, KEEP_BPM, MIN_BPM, TempoOctaveJudge


def _analyzer_after_a_sweep(bpm: float, pulse_bpm: float) -> MultiBandOnsetAudioAnalyzer:
    """A real analyzer whose look-ahead holds clicks at `pulse_bpm`, as if a sweep had just chosen `bpm`."""
    a = MultiBandOnsetAudioAnalyzer()
    a.odf_buffer.fill(0.0)
    period = 60.0 * a.odf_fps / pulse_bpm
    k = 0.0
    while k < len(a.odf_buffer):
        a.odf_buffer[int(k)] = 10.0
        k += period
    np.multiply(a.odf_buffer[-a.M:], a.decay_curve, out=a.y_lookahead_weighted)
    np.subtract(a.y_lookahead_weighted, np.mean(a.y_lookahead_weighted), out=a.y_centered)
    a.bpm = bpm
    a.time_since_sweep = 0.0
    return a


class TestTempoOctaveJudge(unittest.TestCase):
    def test_reports_the_tempo_or_its_half(self):
        j = TempoOctaveJudge()
        self.assertEqual(j.report(168.0), 168.0)
        j.half = True
        self.assertEqual(j.report(168.0), 84.0)
        j.reset()
        self.assertFalse(j.half)

    def test_a_doubled_slow_pulse_is_halved(self):
        a = _analyzer_after_a_sweep(bpm=168.0, pulse_bpm=84.0)     # onsets every slow beat, tempo read at double
        self._sweeps(a._octave, 15, 168.0, 84.0)
        self.assertTrue(a._octave.half)
        self.assertAlmostEqual(a.effective_bpm, 84.0)
        self.assertAlmostEqual(a.standalone_bpm, 84.0)
        self.assertEqual(a.bpm, 168.0)                              # the analyzer's own tempo is untouched

    def test_a_real_fast_pulse_is_kept(self):
        a = _analyzer_after_a_sweep(bpm=168.0, pulse_bpm=168.0)    # onsets on every fast beat: half fits poorly
        self._sweeps(a._octave, 15, 168.0, 168.0)
        self.assertFalse(a._octave.half)
        self.assertAlmostEqual(a.effective_bpm, 168.0)

    def test_a_slow_tempo_is_never_halved(self):
        a = _analyzer_after_a_sweep(bpm=MIN_BPM - 1.0, pulse_bpm=(MIN_BPM - 1.0) / 2.0)
        a._octave.update_from(a)
        self.assertFalse(a._octave.half)
        a = _analyzer_after_a_sweep(bpm=KEEP_BPM - 1.0, pulse_bpm=(KEEP_BPM - 1.0) / 2.0)
        a._octave.half = True
        a._octave.update_from(a)
        self.assertFalse(a._octave.half)

    def test_no_sweep_keeps_the_last_decision(self):
        a = _analyzer_after_a_sweep(bpm=168.0, pulse_bpm=168.0)
        a._octave.half = True
        a.time_since_sweep = 0.1
        a._octave.update_from(a)
        self.assertTrue(a._octave.half)

    def _sweeps(self, judge, seconds, bpm, pulse_bpm):
        """Sweeps for some seconds. Returns how many times the choice changed."""
        a, changes = _analyzer_after_a_sweep(bpm=bpm, pulse_bpm=pulse_bpm), 0
        for _ in range(int(seconds * FPS)):
            was = judge.half
            judge.update_from(a)
            changes += judge.half != was
        return changes

    def test_the_choice_is_held(self):
        j = TempoOctaveJudge()
        self._sweeps(j, 30, 168.0, 84.0)
        self.assertTrue(j.half)
        changes = 0
        for _ in range(10):                                         # the music hesitates, the choice does not
            changes += self._sweeps(j, 4, 168.0, 168.0) + self._sweeps(j, 4, 168.0, 84.0)
        self.assertEqual((changes, j.half), (0, True))
        self.assertEqual(self._sweeps(j, 10, MIN_BPM - 5.0, (MIN_BPM - 5.0) / 2.0), 0)    # just under the limit
        self.assertTrue(j.half)
        self.assertEqual(self._sweeps(j, 40, 168.0, 168.0), 1)      # really fast for long enough
        self.assertFalse(j.half)

    def test_reset_of_the_analyzer_clears_it(self):
        a = _analyzer_after_a_sweep(bpm=168.0, pulse_bpm=84.0)
        a._octave.half = True
        a.reset()
        self.assertFalse(a._octave.half)

    def test_axiom_02_a_decision_allocates_nothing(self):
        a = _analyzer_after_a_sweep(bpm=168.0, pulse_bpm=84.0)
        a._octave.update_from(a)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for _ in range(300):
            a._octave.update_from(a)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "TempoOctaveJudge.py" in s.traceback[0].filename]
        grown = sum(s.size_diff for s in stats if s.size_diff > 0)
        self.assertLess(grown, 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
