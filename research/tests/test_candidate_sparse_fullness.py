"""`fullness` with its memory read every 15 heard ticks (work list M12, run 2026-12-08_fullness_sparse_memory),
promoted into music/FullnessSignal.py on 2026-12-08. Played on a made-up song through the production Listener."""
from __future__ import annotations

import unittest

import numpy as np


class SparseFullnessOnAMadeUpSong(unittest.TestCase):

    LOOKAHEAD = 1.0

    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from research.experiments.models.SparseFullnessAudioAnalyzer import SparseFullnessAudioAnalyzer
        from tools.choreography_probe import HOP, OfflineClock, step_listener
        from tools.listener_config import build_listener_infos

        sr = 44100
        rng = np.random.default_rng(1)
        t = np.arange(12 * sr) / sr
        mono = (0.05 * rng.standard_normal(len(t)) + 0.3 * np.sin(2 * np.pi * 110.0 * t)).astype(np.float32)
        mono[: 2 * sr] *= 0.0                                   # two seconds of silence first
        infos = build_listener_infos()
        infos["fakeDelay"] = cls.LOOKAHEAD
        lead = int(cls.LOOKAHEAD * 60)
        n = len(mono) // HOP
        cls.early, cls.values = [], []
        with OfflineClock() as clock:
            listener = Listener(infos, analyzer_class=SparseFullnessAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(n + lead):
                step_listener(listener, mono, k * HOP, clock)
                v = listener.signals.fullness
                if k < lead - 2:
                    cls.early.append(v)
                elif v is not None:
                    cls.values.append(v)

    def test_slot_is_none_until_the_speakers_reach_the_music(self):
        self.assertTrue(all(v is None for v in self.early))

    def test_values_stay_between_zero_and_one(self):
        v = np.array(self.values)
        self.assertGreater(len(v), 100)
        self.assertTrue(np.all((v >= 0.0) & (v <= 1.0)))
        self.assertGreater(v.max(), 0.0)                       # the noise and the tone make some octaves busy


class TheMemoryIsReadFourTimesASecond(unittest.TestCase):

    def test_read_on_the_first_heard_tick_then_every_learn_every(self):
        from music.AudioIngestion import AudioIngestion
        from music.FullnessSignal import LEARN_EVERY, FullnessSignal

        class Sig:
            fullness = None

        ing = AudioIngestion({"useMicrophone": False})
        f, s = FullnessSignal(ing, 1.0), Sig()
        r = np.random.default_rng(2)
        reads = []
        for k in range(400):
            ing.multiband_fft_values[:] = 200.0 * (1.0 + 2.0 * r.random(ing.nb_multiband))
            f.update(k / 60.0, 1 / 60.0, s)
            if f._known and f._since == 0:                      # the memory was just read
                reads.append(k)
        self.assertEqual(LEARN_EVERY, 15)
        self.assertGreater(len(reads), 10)
        self.assertTrue(all(b - a == LEARN_EVERY for a, b in zip(reads, reads[1:])))


if __name__ == "__main__":
    unittest.main()
