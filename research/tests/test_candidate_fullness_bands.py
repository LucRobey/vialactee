"""Tests for the lab candidate BandFullnessAudioAnalyzer (`fullness` slot), running inside the production Listener
on a made-up song: wide noise, then a low tone alone, then silence, then the same noise again."""
import unittest

import numpy as np

LOOKAHEAD = 1.0


class TestFullnessCandidateInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from research.experiments.models.BandFullnessAudioAnalyzer import BandFullnessAudioAnalyzer
        from tools.choreography_probe import HOP, OfflineClock, step_listener
        from tools.listener_config import build_listener_infos

        sr = 44100
        noise = np.random.default_rng(1).normal(0.0, 0.2, 4 * sr).astype(np.float32)
        tone = (0.2 * np.sin(2 * np.pi * 110.0 * np.arange(4 * sr) / sr)).astype(np.float32)
        mono = np.concatenate([noise, tone, np.zeros(4 * sr, np.float32), noise]).astype(np.float32)
        infos = build_listener_infos()
        infos["fakeDelay"] = LOOKAHEAD
        lead = int(LOOKAHEAD * 60)
        n = len(mono) // HOP
        cls.value = np.full(n, np.nan)
        cls.early = []
        with OfflineClock() as clock:
            listener = Listener(infos, analyzer_class=BandFullnessAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(n + lead):
                step_listener(listener, mono, k * HOP, clock)
                v = listener.signals.fullness
                if k < lead - 2:
                    cls.early.append(v)
                if k >= lead and v is not None:
                    cls.value[k - lead] = v
            listener.reset()
            cls.after_reset = listener.signals.fullness
            step_listener(listener, mono, 0, clock)
            cls.first_after_reset = listener.signals.fullness

    def _between(self, a, b):
        return self.value[int(a * 60): int(b * 60)]

    def test_slot_stays_empty_until_the_speakers_reach_the_music(self):
        self.assertTrue(self.early)
        self.assertTrue(all(v is None for v in self.early))

    def test_values_stay_between_zero_and_one(self):
        said = self.value[np.isfinite(self.value)]
        self.assertTrue(len(said))
        self.assertGreaterEqual(float(said.min()), 0.0)
        self.assertLessEqual(float(said.max()), 1.0)

    def test_wide_noise_reads_full(self):
        # about 0.85, not 1: white noise is over 20 dB weaker in its lowest octaves than in its highest one
        self.assertGreater(float(np.mean(self._between(1.0, 3.0))), 0.8)

    def test_a_low_tone_alone_reads_sparse(self):
        # about 3 octaves of 8, not 1: the lowest bands of the front end are wider than an octave
        self.assertLess(float(np.mean(self._between(5.0, 7.0))), 0.45)

    def test_the_change_lands_at_speaker_time(self):
        crossing = np.flatnonzero(self._between(3.0, 5.0) < 0.6)[0] / 60.0 + 3.0
        self.assertAlmostEqual(float(crossing), 4.0, delta=0.3)       # the levels are averaged over 0.5 s

    def test_silence_reads_zero(self):
        self.assertTrue(np.all(self._between(8.5, 11.5) == 0.0))

    def test_reset_empties_the_slot_and_the_delay_line(self):
        self.assertIsNone(self.after_reset)
        self.assertIsNone(self.first_after_reset)


if __name__ == "__main__":
    unittest.main()
