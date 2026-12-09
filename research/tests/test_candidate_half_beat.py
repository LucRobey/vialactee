"""Tests for HalfBeatAudioAnalyzer (run 2026-12-09_slow_beats, promoted 2026-12-09 into music/BeatPlanner.py): in the
production Listener on a made-up song, and the halving rule of the planner on hand-made beats."""
import unittest

import numpy as np

LOOKAHEAD = 5.0
SR = 44100


def _song() -> np.ndarray:
    """Thumps at 120 BPM for 20 s, then silence."""
    t = np.arange(int(0.5 * SR)) / SR
    thump = (0.8 * np.exp(-t / 0.03) * np.sin(2 * np.pi * 55.0 * t)).astype(np.float32)
    return np.concatenate([np.zeros(SR // 2, np.float32), np.concatenate([thump] * 40), np.zeros(3 * SR, np.float32)])


class TestHalfBeatInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from music.api import Listener
        from research.experiments.models.HalfBeatAudioAnalyzer import HalfBeatAudioAnalyzer
        from tools.choreography_probe import HOP, OfflineClock, step_listener
        from tools.listener_config import build_listener_infos

        mono = _song()
        infos = build_listener_infos()
        infos["fakeDelay"] = LOOKAHEAD
        lead = int(LOOKAHEAD * 60)
        n = len(mono) // HOP
        cls.early, cls.beats = [], []
        with OfflineClock() as clock:
            listener = Listener(infos, analyzer_class=HalfBeatAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(n + lead):
                step_listener(listener, mono, k * HOP, clock)
                b = listener.signals.beat
                if k < lead - 2:
                    cls.early.append(bool(b))
                elif b:
                    cls.beats.append(k - lead)

    def test_no_beat_before_the_music_reaches_the_speakers(self):
        self.assertTrue(self.early)
        self.assertFalse(any(self.early))

    def test_a_song_at_120_bpm_keeps_every_beat(self):
        # under 140 BPM nothing is halved: about two beats a second while the thumps play
        inside = [k for k in self.beats if 120 <= k < 1200]
        self.assertGreater(len(inside), 25)


class TestHalvingRule(unittest.TestCase):
    """The rule as promoted into music/BeatPlanner.py. Beats at 180 BPM: every 20 ticks, the odd ones with a high-band
    rise. Judged doubled, only the odd ones stay."""

    def _queued(self, half):
        from music.BeatPlanner import BeatPlanner

        p = BeatPlanner(True)
        p._lag = 180
        rises = np.zeros(32)
        n = 60 * 30
        for k in range(n):
            rises.fill(0.0)
            if k % 20 == 0:
                rises[:4] = 5.0
                if (k // 20) % 2 == 1:
                    rises[20:32] = 3.0
            p._plan(k / 60.0, rises, 180.0, half)
        q = [p._q[(p._q_r + i) % len(p._q)] for i in range(p._q_n)]
        return np.round(np.array(q) * 60).astype(int)

    def test_judged_doubled_keeps_the_half_with_the_high_bands(self):
        q = self._queued(True)
        late = q[q > 60 * 20]                       # after the judge's share has passed one half
        self.assertTrue(len(late) > 5)
        self.assertTrue(all((k // 20) % 2 == 1 for k in late))

    def test_not_judged_doubled_keeps_every_beat(self):
        q = self._queued(False)
        late = q[q > 60 * 20]
        self.assertTrue(any((k // 20) % 2 == 0 for k in late))
        self.assertTrue(any((k // 20) % 2 == 1 for k in late))


if __name__ == "__main__":
    unittest.main()
