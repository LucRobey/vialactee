"""Tests for the lab candidate OctaveJudgeAudioAnalyzer (`bpm` halved when half the tempo fits nearly as well),
running inside the production Listener on a made-up song: a slow groove at 84 BPM (a low thump on every beat, a
softer click on every eighth note), the kind of song production tends to read at double tempo, then silence."""
import unittest

import numpy as np

LOOKAHEAD = 1.0
SR = 44100


def _song() -> np.ndarray:
    beat = 60.0 / 84.0
    n = int(24.0 * SR)
    mono = (0.01 * np.random.default_rng(0).standard_normal(n)).astype(np.float32)
    t = np.arange(int(0.12 * SR)) / SR
    thump = (0.8 * np.exp(-t / 0.04) * np.sin(2 * np.pi * 60.0 * t)).astype(np.float32)
    click = (0.25 * np.exp(-t / 0.01) * np.sin(2 * np.pi * 3000.0 * t)).astype(np.float32)
    k = 1.0
    while k < 20.0:
        for start, sound in ((k, thump), (k, click), (k + beat / 2.0, click)):
            i = int(start * SR)
            mono[i:i + len(sound)] += sound[:max(0, n - i)]
        k += beat
    mono[int(21.0 * SR):] = 0.0
    return mono


def _run(analyzer_class):
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, step_listener
    from tools.listener_config import build_listener_infos

    mono = _song()
    infos = build_listener_infos()
    infos["fakeDelay"] = LOOKAHEAD
    n = len(mono) // HOP
    bpm, raw, beat = np.zeros(n), np.zeros(n), np.zeros(n, dtype=bool)
    with OfflineClock() as clock:
        kw = {} if analyzer_class is None else {"analyzer_class": analyzer_class}
        listener = Listener(infos, **kw)
        listener.dynamic_audio_latency = 0.0
        last = listener.beat_count
        for k in range(n):
            step_listener(listener, mono, k * HOP, clock)
            bpm[k] = float(listener.signals.bpm)
            raw[k] = float(listener.analyzer.bpm)
            beat[k] = bool(listener.is_beat) or listener.beat_count > last
            last = listener.beat_count
    return bpm, raw, beat


class TestOctaveJudgeCandidateInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from research.experiments.models.OctaveJudgeAudioAnalyzer import OctaveJudgeAudioAnalyzer

        cls.bpm, cls.raw, cls.beat = _run(OctaveJudgeAudioAnalyzer)
        _, cls.prod_raw, cls.prod_beat = _run(None)   # promoted 2026-12-04: production now reports the half too

    def test_reported_tempo_is_production_tempo_or_its_half(self):
        full = np.isclose(self.bpm, self.raw)
        half = np.isclose(self.bpm, self.raw / 2.0)
        self.assertTrue(np.all(full | half))

    def test_only_a_fast_tempo_is_halved(self):
        half = np.isclose(self.bpm, self.raw / 2.0) & ~np.isclose(self.bpm, self.raw)
        self.assertTrue(np.all(self.raw[half] >= 140.0))

    def test_values_stay_in_range(self):
        self.assertGreaterEqual(float(self.bpm.min()), 30.0)
        self.assertLessEqual(float(self.bpm.max()), 200.0)

    def test_production_tempo_follower_and_beats_are_untouched(self):
        np.testing.assert_allclose(self.raw, self.prod_raw)
        np.testing.assert_array_equal(self.beat, self.prod_beat)


if __name__ == "__main__":
    unittest.main()
