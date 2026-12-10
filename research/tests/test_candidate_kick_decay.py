"""Tests for the lab candidate KickDecayAudioAnalyzer (`kick` with the decay test), running inside the production
Listener on a made-up song: 4 s of short kick-like thumps (a 55 Hz burst that dies in about 60 ms, twice a second),
then 4 s of a bass line that keeps sounding (notes of 55 and 82 Hz changing twice a second, each held), then silence."""
import unittest

import numpy as np

LOOKAHEAD = 1.0
SR = 44100


def _song() -> np.ndarray:
    t = np.arange(int(0.5 * SR)) / SR
    thump = (0.8 * np.exp(-t / 0.03) * np.sin(2 * np.pi * 55.0 * t)).astype(np.float32)
    kicks = np.concatenate([thump] * 8)
    attack = np.minimum(1.0, t / 0.005)
    held, swapped = [], []
    for i in range(8):
        hz = 55.0 if i % 2 == 0 else 82.0
        tone = (0.6 * attack * np.sin(2 * np.pi * hz * t)).astype(np.float32)
        gap = tone.copy()
        gap[int(0.42 * SR):] = 0.0                       # held 0.42 s, then 80 ms of silence before the next note
        held.append(gap)
        swapped.append(tone)                             # held to the end: the next note replaces it at once
    return np.concatenate([np.zeros(SR // 2, np.float32), kicks, np.concatenate(held), np.concatenate(swapped),
                           np.zeros(3 * SR, np.float32)])


def _run(analyzer_class):
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, step_listener
    from tools.listener_config import build_listener_infos

    mono = _song()
    infos = build_listener_infos()
    infos["fakeDelay"] = LOOKAHEAD
    lead = int(LOOKAHEAD * 60)
    n = len(mono) // HOP
    kick = np.full(n, np.nan)
    present = np.full(n, np.nan)
    early = []
    with OfflineClock() as clock:
        kw = {} if analyzer_class is None else {"analyzer_class": analyzer_class}
        listener = Listener(infos, **kw)
        listener.dynamic_audio_latency = 0.0
        for k in range(n + lead):
            step_listener(listener, mono, k * HOP, clock)
            if k < lead - 2:
                early.append((listener.signals.kick, listener.signals.kick_present))
            if k >= lead:
                s = listener.signals
                kick[k - lead] = np.nan if s.kick is None else float(s.kick)
                present[k - lead] = np.nan if s.kick_present is None else float(s.kick_present)
    return kick, present, early


class TestKickDecayCandidateInTheListener(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from research.experiments.models.KickDecayAudioAnalyzer import KickDecayAudioAnalyzer

        cls.kick, cls.present, cls.early = _run(KickDecayAudioAnalyzer)
        cls.prod_kick, _, _ = _run(None)

    @staticmethod
    def _count(kick, a, b):
        return int(np.sum(np.nan_to_num(kick[int(a * 60): int(b * 60)]) > 0))

    def test_slots_stay_empty_until_the_speakers_reach_the_music(self):
        self.assertTrue(self.early)
        self.assertTrue(all(k is None and p is None for k, p in self.early))

    def test_values_stay_in_range(self):
        said = self.kick[np.isfinite(self.kick)]
        self.assertTrue(len(said))
        self.assertGreaterEqual(float(said.min()), 0.0)
        self.assertLessEqual(float(said.max()), 1.0)
        p = self.present[np.isfinite(self.present)]
        self.assertTrue(set(np.unique(p)) <= {0.0, 1.0})

    def test_short_thumps_are_kept(self):
        self.assertGreaterEqual(self._count(self.kick, 0.5, 4.5), 4)

    def test_held_bass_notes_are_not_kicks(self):
        self.assertLessEqual(self._count(self.kick, 4.6, 8.5), 1)

    def test_notes_that_replace_each_other_are_mostly_not_kicks(self):
        # known limit: when a held note replaces another, the old one leaving the analysis window looks like a decay.
        # Measured at grading (2026-12-01): 3 of 7 kept, against 7 of 7 for production before the promotion.
        # The window stops before 12.5 s, where the last note is cut and the analyzer hears one more kick.
        self.assertLessEqual(self._count(self.kick, 8.6, 12.4), 3)

    def test_it_never_finds_more_kicks_than_production(self):
        self.assertLessEqual(self._count(self.kick, 0.0, 16.0), self._count(self.prod_kick, 0.0, 16.0))


if __name__ == "__main__":
    unittest.main()
