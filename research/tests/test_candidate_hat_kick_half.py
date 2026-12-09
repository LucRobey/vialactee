"""Tests for HatKickHalfAudioAnalyzer (run 2026-12-09_beat_misses, promoted into music/BeatPlanner.py): silent before the music reaches the speakers, and the
half of the doubled beats is chosen on hats and kick together."""
import unittest

import numpy as np


class TestInTheListener(unittest.TestCase):
    def test_no_beat_before_the_music_reaches_the_speakers(self):
        from music.api import Listener
        from research.experiments.models.HatKickHalfAudioAnalyzer import HatKickHalfAudioAnalyzer
        from research.tests.test_candidate_half_beat import LOOKAHEAD, _song
        from tools.choreography_probe import HOP, OfflineClock, step_listener
        from tools.listener_config import build_listener_infos

        mono = _song()
        infos = build_listener_infos()
        infos["fakeDelay"] = LOOKAHEAD
        lead = int(LOOKAHEAD * 60)
        early = late = 0
        with OfflineClock() as clock:
            listener = Listener(infos, analyzer_class=HatKickHalfAudioAnalyzer)
            listener.dynamic_audio_latency = 0.0
            for k in range(len(mono) // HOP + lead):
                step_listener(listener, mono, k * HOP, clock)
                if listener.signals.beat:
                    if k < lead - 2:
                        early += 1
                    else:
                        late += 1
        self.assertEqual(early, 0)
        self.assertGreater(late, 25)


class TestWhichHalf(unittest.TestCase):
    """Beats at 180 BPM, every 20 ticks; `even` and `odd` are the (kick, hats) rise per band of each half."""

    def _late_parities(self, cls, even, odd):
        p = cls(True)
        p._lag = 180
        rises = np.zeros(32)
        for k in range(60 * 30):
            rises.fill(0.0)
            if k % 20 == 0:
                low, high = odd if (k // 20) % 2 else even
                rises[:4] = low
                rises[20:32] = high
            p._plan(k / 60.0, rises, 180.0, True)
        q = np.round(np.array([p._q[(p._q_r + i) % len(p._q)] for i in range(p._q_n)]) * 60).astype(int)
        late = q[q > 60 * 20]
        self.assertGreater(len(late), 5)
        return {int(k // 20) % 2 for k in late}

    def test_the_kick_breaks_a_near_tie_of_the_hats(self):
        from music.BeatPlanner import BeatPlanner
        even, odd = (6.0, 1.0), (3.0, 1.1)          # even: twice the kick, 10% less hats
        self.assertEqual(self._late_parities(BeatPlanner, even, odd), {0})

    def test_much_louder_hats_still_win_over_a_slightly_louder_kick(self):
        from music.BeatPlanner import BeatPlanner
        self.assertEqual(self._late_parities(BeatPlanner, (6.0, 0.3), (5.0, 3.0)), {1})


if __name__ == "__main__":
    unittest.main()
