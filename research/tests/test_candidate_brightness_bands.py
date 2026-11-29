"""Tests for the lab candidate BandBrightnessAudioAnalyzer (`brightness` slot), running inside the production
Listener on a made-up song: a low tone, then a high tone, then silence."""
import unittest

import numpy as np

LOOKAHEAD = 1.0
LOW_HZ, HIGH_HZ = 220.0, 2000.0


class TestBrightnessCandidateInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from research.experiments.models.BandBrightnessAudioAnalyzer import BandBrightnessAudioAnalyzer
        from tools.choreography_probe import HOP, OfflineClock, step_listener
        from tools.listener_config import build_listener_infos

        sr = 44100
        t = np.arange(4 * sr) / sr
        low = (0.5 * np.sin(2 * np.pi * LOW_HZ * t)).astype(np.float32)
        high = (0.5 * np.sin(2 * np.pi * HIGH_HZ * t)).astype(np.float32)
        mono = np.concatenate([low, high, np.zeros(4 * sr, np.float32)])
        infos = build_listener_infos()
        infos["fakeDelay"] = LOOKAHEAD
        lead = int(LOOKAHEAD * 60)
        n = len(mono) // HOP
        cls.value = np.full(n, np.nan)
        cls.early = []
        with OfflineClock() as clock:
            listener = Listener(infos, analyzer_class=BandBrightnessAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(n + lead):
                step_listener(listener, mono, k * HOP, clock)
                v = listener.signals.brightness
                if k < lead - 2:
                    cls.early.append(v)
                if k >= lead and v is not None:
                    cls.value[k - lead] = v
            listener.reset()
            cls.after_reset = listener.signals.brightness
            step_listener(listener, mono, 0, clock)
            cls.first_after_reset = listener.signals.brightness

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

    def test_a_tone_reads_where_it_is_on_the_scale(self):
        for hz, a, b in ((LOW_HZ, 1.0, 3.0), (HIGH_HZ, 5.0, 7.0)):
            expected = np.log2(hz / 100.0) / 5.0            # 0 at 100 Hz, 0.2 per octave
            self.assertAlmostEqual(float(np.mean(self._between(a, b))), float(expected), delta=0.08)

    def test_the_change_of_tone_lands_at_speaker_time(self):
        middle = 0.5 * (np.mean(self._between(1.0, 3.0)) + np.mean(self._between(5.0, 7.0)))
        crossing = np.flatnonzero(self._between(3.0, 5.0) > middle)[0] / 60.0 + 3.0
        self.assertAlmostEqual(float(crossing), 4.0, delta=0.06)

    def test_slot_is_empty_in_silence(self):
        self.assertTrue(np.all(np.isnan(self._between(8.2, 11.5))))

    def test_reset_empties_the_slot_and_the_delay_line(self):
        self.assertIsNone(self.after_reset)
        self.assertIsNone(self.first_after_reset)


if __name__ == "__main__":
    unittest.main()
