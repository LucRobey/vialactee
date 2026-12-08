"""Tests for the attack share promoted into production (`no_beat` slot, run 2026-12-08_no_beat_pulse).

BandKickSignals is driven directly with made-up band levels, so the attack share is known: a held low note (no
rise at all) and a pulsing low end (hits that die away), both with a tempo judge that is sure of itself and no kick.
Then the main analyzer runs inside the production Listener on a made-up song."""
import types
import unittest

import numpy as np

from music.BandKickSignals import BandKickSignals

FPS = 60
LOOKAHEAD = 5.0
NB_BANDS = 32


def _slots():
    return types.SimpleNamespace(band_bass=None, band_mid=None, band_high=None, kick=None, kick_present=None, no_beat=None)


def _drive(low_level_of_tick, seconds: float, confidence: float = 0.9):
    """Feed BandKickSignals with the three lowest bands at low_level_of_tick(k), the others at 1, no kick stream."""
    s = BandKickSignals(NB_BANDS, LOOKAHEAD)
    sig = _slots()
    bands = np.ones(NB_BANDS)
    said = []
    for k in range(int(seconds * FPS)):
        bands[:3] = low_level_of_tick(k)
        s.update(1000.0 + k / FPS, 1.0 / FPS, bands, 0.0, 0.0, sig, confidence)
        said.append(sig.no_beat)
    return said


class TestAttackShare(unittest.TestCase):
    def test_slot_is_none_until_the_speakers_reach_the_music(self):
        said = _drive(lambda k: 100.0, 12.0)
        self.assertTrue(all(v is None for v in said[: int(LOOKAHEAD * FPS) - 1]))
        self.assertTrue(all(isinstance(v, bool) for v in said[int(LOOKAHEAD * FPS) + 1:]))

    def test_a_held_low_note_says_no_beat_even_with_a_sure_judge(self):
        said = _drive(lambda k: 100.0, 20.0)
        self.assertTrue(all(said[int(10 * FPS):]))

    def test_a_low_end_that_is_hit_says_beat_with_a_sure_judge(self):
        # a hit every half second that falls back to a tenth within 0.1 s: a large rise for the level held
        said = _drive(lambda k: 10.0 + 90.0 * max(0.0, 1.0 - (k % 30) / 6.0), 20.0)
        self.assertFalse(any(said[int(10 * FPS):]))

    def test_an_unsure_judge_still_says_no_beat_without_kicks(self):
        said = _drive(lambda k: 10.0 + 90.0 * max(0.0, 1.0 - (k % 30) / 6.0), 20.0, confidence=0.1)
        self.assertTrue(all(said[int(10 * FPS):]))

    def test_reset_starts_again_from_nothing(self):
        s = BandKickSignals(NB_BANDS, LOOKAHEAD)
        sig = _slots()
        bands = np.full(NB_BANDS, 50.0)
        for k in range(600):
            s.update(1000.0 + k / FPS, 1.0 / FPS, bands, 0.0, 0.0, sig, 0.9)
        s.reset()
        self.assertEqual((s._attack._n, s._attack._lo, s._attack._hi), (0, 0, 0))
        self.assertEqual((s._attack._sum_rise, s._attack._sum_level), (0.0, 0.0))


class TestCandidateInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from tools.choreography_probe import HOP, OfflineClock, step_listener
        from tools.listener_config import build_listener_infos

        sr = 44100
        t = np.arange(14 * sr) / sr
        mono = (0.3 * np.sin(2 * np.pi * 80.0 * t)).astype(np.float32)        # a held low note
        infos = build_listener_infos()
        infos["fakeDelay"] = 1.0
        n = len(mono) // HOP
        cls.said = []
        with OfflineClock() as clock:
            listener = Listener(infos, analyzer_class=MultiBandOnsetAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            cls.kind = type(listener.analyzer._band_kick).__name__
            for k in range(n):
                step_listener(listener, mono, k * HOP, clock)
                cls.said.append(listener.signals.no_beat)

    def test_the_main_analyzer_uses_band_kick_signals(self):
        self.assertEqual(self.kind, "BandKickSignals")

    def test_slot_is_none_first_then_true_or_false(self):
        self.assertIsNone(self.said[0])
        later = [v for v in self.said[-120:]]
        self.assertTrue(all(isinstance(v, bool) for v in later))

    def test_a_held_note_is_no_beat(self):
        self.assertTrue(all(self.said[-120:]))


if __name__ == "__main__":
    unittest.main()
