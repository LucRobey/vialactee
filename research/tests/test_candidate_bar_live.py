"""BarLiveAudioAnalyzer (run 2026-12-29_bar_position_live): the bar count with live sound, and unchanged with the 5 s look-ahead.
Uses the scripted kick, snare and chords of tests/test_bar_position_signal.py."""
import unittest

from music.BarPositionSignal import BarPositionSignal
from music.MusicSignals import MusicSignals
from research.experiments.models.BarLiveAudioAnalyzer import BarPositionLive
from tests.test_bar_position_signal import EVERY, FPS, _inputs


def _play(bar, seconds=30):
    signals, seen = MusicSignals(), []
    for k in range(seconds * FPS):
        rises, levels = _inputs(k)
        bar.update(k / FPS, 1.0 / FPS, rises, levels, k % EVERY == 0, (k % EVERY) / EVERY, 120.0, signals)
        seen.append(signals.bar_position)
    return seen


class TestBarLive(unittest.TestCase):
    def _right(self, bar):
        seen = _play(bar)
        beats = range(15 * FPS, 30 * FPS, EVERY)
        return sum(seen[k + 5] == (k // EVERY) % 4 + 1 for k in beats) / len(beats)

    def test_counts_the_bar_with_live_sound(self):
        self.assertGreater(self._right(BarPositionLive(0.0)), 0.9)

    def test_todays_count_does_not(self):
        self.assertLess(self._right(BarPositionSignal(0.0)), 0.5)

    def test_nothing_changes_with_the_look_ahead_of_the_app(self):
        self.assertEqual(_play(BarPositionLive(5.0)), _play(BarPositionSignal(5.0)))

    def test_reset_forgets_the_waiting_beats(self):
        bar = BarPositionLive(0.0)
        _play(bar, 5)
        bar.reset()
        self.assertEqual(bar._waiting, [])


if __name__ == "__main__":
    unittest.main()
