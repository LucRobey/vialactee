"""Tests for the lab candidate BarPositionAudioAnalyzer (`bar_position` slot), running inside the production Listener
on a made-up song: a rock pattern at 120 BPM (kick on beats 1 and 3, snare on 2 and 4, a held chord that changes on
every beat 1), 20 s long, then silence."""
import unittest

import numpy as np

LOOKAHEAD = 1.0
SR = 44100
BEAT = 0.5          # 120 BPM


def _song() -> np.ndarray:
    n = int(20 * SR)
    out = np.zeros(n + 2 * SR, np.float32)
    t = np.arange(int(0.2 * SR)) / SR
    kick = 0.8 * np.exp(-t / 0.04) * np.sin(2 * np.pi * 55.0 * t)
    rng = np.random.default_rng(0)
    snare = 0.5 * np.exp(-t / 0.05) * rng.standard_normal(len(t))
    chords = ((220.0, 277.2, 329.6), (196.0, 246.9, 293.7), (174.6, 220.0, 261.6), (164.8, 207.7, 246.9))
    bar = int(4 * BEAT * SR)
    tb = np.arange(bar) / SR
    for i, start in enumerate(range(0, n - bar, bar)):
        f = chords[i % 4]
        out[start:start + bar] += 0.08 * sum(np.sin(2 * np.pi * fr * tb) for fr in f)
        for b in range(4):
            s = start + int(b * BEAT * SR)
            hit = kick if b in (0, 2) else snare
            out[s:s + len(hit)] += hit
    return out


class TestBarPositionCandidateInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from research.experiments.models.BarPositionAudioAnalyzer import BarPositionAudioAnalyzer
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
            listener = Listener(infos, analyzer_class=BarPositionAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(n + lead):
                step_listener(listener, mono, k * HOP, clock)
                v = listener.signals.bar_position
                if k < lead - 2:
                    cls.early.append(v)
                if k >= lead and v is not None:
                    cls.value[k - lead] = v
            listener.reset()
            cls.after_reset = listener.signals.bar_position

    def test_slot_stays_empty_until_the_speakers_reach_the_music(self):
        self.assertTrue(self.early)
        self.assertTrue(all(v is None for v in self.early))

    def test_values_are_whole_positions_from_zero_to_four(self):
        said = self.value[np.isfinite(self.value)]
        self.assertTrue(len(said))
        self.assertTrue(set(np.unique(said)).issubset({0.0, 1.0, 2.0, 3.0, 4.0}))

    def test_counts_through_the_bar_once_the_beat_is_found(self):
        said = self.value[int(8 * 60):int(19 * 60)]
        said = said[np.isfinite(said)]
        self.assertTrue({1.0, 2.0, 3.0, 4.0}.issubset(set(np.unique(said))))
        changes = said[1:][said[1:] != said[:-1]]
        prev = said[:-1][said[1:] != said[:-1]]
        steps = (changes - prev) % 4
        self.assertGreater(float(np.mean(steps == 1)), 0.8)      # mostly 1 -> 2 -> 3 -> 4 -> 1

    def test_reset_empties_the_slot(self):
        self.assertIsNone(self.after_reset)


if __name__ == "__main__":
    unittest.main()
