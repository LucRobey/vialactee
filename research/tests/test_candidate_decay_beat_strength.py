"""Tests for the lab candidate DecayBeatStrengthAudioAnalyzer (`beat_strength` slot, run 2026-12-08_beat_strength_decay):
in the production Listener on a made-up song (kick-like thumps, then held bass notes, then silence), and the decay
weight alone on hand-made rises and levels."""
import math
import unittest

import numpy as np

LOOKAHEAD = 1.0
SR = 44100


def _song() -> np.ndarray:
    t = np.arange(int(0.5 * SR)) / SR
    thump = (0.8 * np.exp(-t / 0.03) * np.sin(2 * np.pi * 55.0 * t)).astype(np.float32)
    note = (0.6 * np.minimum(1.0, t / 0.005) * np.sin(2 * np.pi * 110.0 * t)).astype(np.float32)
    return np.concatenate([np.zeros(SR // 2, np.float32), np.concatenate([thump] * 8), np.concatenate([note] * 8),
                           np.zeros(3 * SR, np.float32)])


class TestDecayBeatStrengthInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from research.experiments.models.DecayBeatStrengthAudioAnalyzer import DecayBeatStrengthAudioAnalyzer
        from tools.choreography_probe import HOP, OfflineClock, step_listener
        from tools.listener_config import build_listener_infos

        mono = _song()
        infos = build_listener_infos()
        infos["fakeDelay"] = LOOKAHEAD
        lead = int(LOOKAHEAD * 60)
        n = len(mono) // HOP
        cls.value = np.full(n, np.nan)
        cls.early = []
        with OfflineClock() as clock:
            listener = Listener(infos, analyzer_class=DecayBeatStrengthAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(n + lead):
                step_listener(listener, mono, k * HOP, clock)
                v = listener.signals.beat_strength
                if k < lead - 2:
                    cls.early.append(v)
                if k >= lead and v is not None:
                    cls.value[k - lead] = v

    def test_slot_stays_empty_until_the_speakers_reach_the_music(self):
        self.assertTrue(self.early)
        self.assertTrue(all(v is None for v in self.early))

    def test_values_stay_between_zero_and_one(self):
        said = self.value[np.isfinite(self.value)]
        self.assertTrue(len(said))
        self.assertGreaterEqual(float(said.min()), 0.0)
        self.assertLessEqual(float(said.max()), 1.0)

    def test_thumps_read_strong(self):
        self.assertGreater(float(np.nanmax(self.value[60:270])), 0.5)


class TestDecayWeight(unittest.TestCase):
    """The same rise counts fully when the low end dies away and half (3 dB less) when it holds."""

    def _x_of_first_rise(self, after_levels):
        from research.experiments.models.DecayBeatStrengthAudioAnalyzer import AFTER, DecayBeatStrengthSignal

        s = DecayBeatStrengthSignal(5.0)
        rises = [0.0] * 32
        levels = [0.0] * 32
        rises[0], levels[0] = 100.0, 100.0          # the hit: a rise of 100 to a level of 100
        s.update_levels(0.0, 1 / 60, rises, levels, None)
        rises[0] = 0.0
        for k in range(1, AFTER + 1):
            levels[0] = after_levels
            s.update_levels(k / 60, 1 / 60, rises, levels, None)
        return float(s._x[0])

    def test_a_dying_hit_counts_fully(self):
        self.assertAlmostEqual(self._x_of_first_rise(40.0), 10 * math.log10(100.0 + 1e-6), places=4)

    def test_a_held_note_counts_half(self):
        self.assertAlmostEqual(self._x_of_first_rise(100.0), 10 * math.log10(50.0 + 1e-6), places=4)


if __name__ == "__main__":
    unittest.main()
