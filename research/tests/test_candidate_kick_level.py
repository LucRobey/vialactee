"""Tests for the lab candidate KickLevelAudioAnalyzer (`kick_level` slot), running inside the production Listener on a
made-up song: 4 s of kick-like thumps (a 55 Hz burst that dies in about 60 ms, twice a second), then 4 s of a held
bass note, then silence."""
import unittest

import numpy as np

LOOKAHEAD = 1.0
SR = 44100


def _song() -> np.ndarray:
    t = np.arange(int(0.5 * SR)) / SR
    thump = (0.8 * np.exp(-t / 0.03) * np.sin(2 * np.pi * 55.0 * t)).astype(np.float32)
    held = (0.6 * np.minimum(1.0, np.arange(4 * SR) / (0.005 * SR)) * np.sin(2 * np.pi * 55.0 * np.arange(4 * SR) / SR)).astype(np.float32)
    return np.concatenate([np.zeros(SR // 2, np.float32), np.concatenate([thump] * 8), held, np.zeros(3 * SR, np.float32)])


class TestKickLevelCandidateInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from research.experiments.models.KickLevelAudioAnalyzer import KickLevelAudioAnalyzer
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
            listener = Listener(infos, analyzer_class=KickLevelAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(n + lead):
                step_listener(listener, mono, k * HOP, clock)
                v = listener.signals.kick_level
                if k < lead - 2:
                    cls.early.append(v)
                if k >= lead and v is not None:
                    cls.value[k - lead] = v
            listener.reset()
            cls.after_reset = listener.signals.kick_level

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

    def test_kicks_peak_and_fall_back_between_them(self):
        kicks = self._between(1.0, 4.4)
        self.assertGreater(float(np.nanmax(kicks)), 0.4)
        self.assertLess(float(np.nanpercentile(kicks, 30)), 0.5 * float(np.nanmax(kicks)))

    def test_a_held_bass_note_reads_lower_than_the_kicks(self):
        self.assertLess(float(np.nanmean(self._between(5.0, 8.4))), 0.5 * float(np.nanmax(self._between(1.0, 4.4))))

    def test_reset_empties_the_slot(self):
        self.assertIsNone(self.after_reset)


if __name__ == "__main__":
    unittest.main()
