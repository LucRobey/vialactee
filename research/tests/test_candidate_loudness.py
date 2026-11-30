"""Tests for the lab candidate BandLoudnessAudioAnalyzer (`loudness` slot), running inside the production Listener
on a made-up song: noise, then the same noise 20 dB quieter, then silence."""
import unittest

import numpy as np

LOOKAHEAD = 1.0
STEP_DB = 20.0


class TestLoudnessCandidateInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from research.experiments.models.BandLoudnessAudioAnalyzer import BandLoudnessAudioAnalyzer
        from tools.choreography_probe import HOP, OfflineClock, step_listener
        from tools.listener_config import build_listener_infos

        sr = 44100
        loud = np.random.default_rng(1).normal(0.0, 0.2, 4 * sr).astype(np.float32)     # about -14 dB
        mono = np.concatenate([loud, loud * 10 ** (-STEP_DB / 20.0), np.zeros(4 * sr, np.float32)]).astype(np.float32)
        infos = build_listener_infos()
        infos["fakeDelay"] = LOOKAHEAD
        lead = int(LOOKAHEAD * 60)
        n = len(mono) // HOP
        cls.value = np.full(n, np.nan)
        cls.early = []
        with OfflineClock() as clock:
            listener = Listener(infos, analyzer_class=BandLoudnessAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(n + lead):
                step_listener(listener, mono, k * HOP, clock)
                v = listener.signals.loudness
                if k < lead - 2:
                    cls.early.append(v)
                if k >= lead and v is not None:
                    cls.value[k - lead] = v
            listener.reset()
            cls.after_reset = listener.signals.loudness
            step_listener(listener, mono, 0, clock)
            cls.first_after_reset = listener.signals.loudness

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

    def test_noise_reads_where_it_is_on_the_fixed_scale(self):
        expected = (20.0 * np.log10(0.2) + 50.0) / 45.0         # 0 at -50 dB, 1 at -5 dB
        self.assertAlmostEqual(float(np.mean(self._between(1.0, 3.0))), float(expected), delta=0.08)

    def test_a_quieter_passage_reads_lower_by_the_same_decibels(self):
        step = np.mean(self._between(1.0, 3.0)) - np.mean(self._between(5.0, 7.0))
        self.assertAlmostEqual(float(step), STEP_DB / 45.0, delta=0.02)      # no automatic gain

    def test_the_change_of_level_lands_at_speaker_time(self):
        middle = 0.5 * (np.mean(self._between(1.0, 3.0)) + np.mean(self._between(5.0, 7.0)))
        crossing = np.flatnonzero(self._between(3.0, 5.0) < middle)[0] / 60.0 + 3.0
        self.assertAlmostEqual(float(crossing), 4.0, delta=0.06)

    def test_silence_reads_zero(self):
        self.assertTrue(np.all(self._between(8.2, 11.5) == 0.0))

    def test_reset_empties_the_slot_and_the_delay_line(self):
        self.assertIsNone(self.after_reset)
        self.assertIsNone(self.first_after_reset)


if __name__ == "__main__":
    unittest.main()
