"""The candidate of run 2026-12-04_beat_lookahead (work list M18), on a made-up song: kicks every 0.5 s."""
import unittest

import numpy as np


class TestLookaheadBeat(unittest.TestCase):
    LOOKAHEAD = 5.0

    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from research.experiments.models.LookaheadBeatAudioAnalyzer import LookaheadBeatAudioAnalyzer
        from tools.choreography_probe import HOP, OfflineClock, step_listener
        from tools.listener_config import build_listener_infos

        sr = 44100
        rng = np.random.default_rng(0)
        mono = (0.02 * rng.standard_normal(24 * sr)).astype(np.float32)
        burst_t = np.arange(int(0.12 * sr)) / sr
        burst = (0.8 * np.sin(2 * np.pi * 60.0 * burst_t) * np.exp(-burst_t / 0.04)).astype(np.float32)
        cls.kicks = np.arange(1.0, 22.0, 0.5)
        for t in cls.kicks:
            i = int(t * sr)
            mono[i : i + len(burst)] += burst
        infos = build_listener_infos()
        infos["fakeDelay"] = cls.LOOKAHEAD
        lead = int(cls.LOOKAHEAD * 60)
        n = len(mono) // HOP
        cls.beat = np.zeros(n)
        cls.phase = np.full(n, np.nan)
        cls.early_beats = 0
        with OfflineClock() as clock:
            listener = Listener(infos, analyzer_class=LookaheadBeatAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(n + lead):
                step_listener(listener, mono, k * HOP, clock)
                if k < lead - 2 and listener.is_beat:
                    cls.early_beats += 1
                i = k - lead
                if 0 <= i < n:
                    cls.beat[i] = 1.0 if listener.is_beat else 0.0
                    cls.phase[i] = float(listener.beat_phase)

    def test_no_beat_before_the_music_reaches_the_speakers(self):
        self.assertEqual(self.early_beats, 0)

    def test_beats_land_on_the_kicks(self):
        found = np.flatnonzero(self.beat > 0) / 60.0
        later = self.kicks[(self.kicks > 6.0) & (self.kicks < 20.0)]
        hits = sum(1 for t in later if len(found) and np.min(np.abs(found - t)) <= 0.05)
        self.assertGreaterEqual(hits, len(later) - 1)
        inside = found[(found > 6.0) & (found < 20.0)]
        self.assertLessEqual(len(inside), len(later) + 1)       # no extra beats between the kicks

    def test_phase_stays_in_range(self):
        ok = np.isfinite(self.phase)
        self.assertTrue(ok.any())
        self.assertGreaterEqual(float(self.phase[ok].min()), 0.0)
        self.assertLess(float(self.phase[ok].max()), 1.0)


if __name__ == "__main__":
    unittest.main()
