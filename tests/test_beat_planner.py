"""
tests/test_beat_planner.py
music/BeatPlanner.py: the beats the main analyzer plays (rhythm_engine.md section 2.D2).

Driven with a scripted analyzer: band rises with a hit every 30 ticks (120 BPM), the flywheel's tempo at 120 BPM.
No beat before the speakers reach the music; then one beat per hit, on the hit's own tick at speaker time, counted in
beat_count; the phase stays in [0, 1); reset forgets everything; a disabled planner changes nothing; a tick allocates
nothing (AXIOM-02).
"""
import tracemalloc
import unittest
from types import SimpleNamespace

import numpy as np

from music.BeatPlanner import BeatPlanner

FPS = 60
LOOKAHEAD = 2.0
LEAD = int(LOOKAHEAD * FPS)
EVERY = 30                                   # a hit every 30 ticks: 120 BPM
OFFSET = 7                                   # the hits fall on ticks 7, 37, 67, ...
SIZE = 64


def _analyzer():
    a = SimpleNamespace(
        dE=np.zeros(32), bpm=120.0, lookahead_seconds=LOOKAHEAD, hardware_latency=0.0,
        ingestion=SimpleNamespace(dynamic_audio_latency=0.0), speaker_phase=0.25,
        beat_count=0, is_beat=False, is_real_beat=False, is_dropped_beat=False, current_beat_tag="Bass/Kick",
        odf_fps=60.0, odf_buffer_size=SIZE * 8, odf_buffer=np.ones(SIZE * 8), rolling_flux_baseline=0.1,
        config=SimpleNamespace(real_beat_baseline_ratio=1.0, real_beat_energy_floor=0.0),
        nb_bands=32, band_flux_buffer=np.zeros((SIZE * 8, 32)), band_flux_write_idx=0,
        kick_bands=[0, 1, 2], snare_mid_bands=[4, 5, 6], hat_bands=[22, 23])
    return a


def _run(p, a, ticks, start=0):
    """Returns the speaker-time ticks of the beats played, the phases seen and the beat_count at the end."""
    beats, phases = [], []
    rng = np.random.default_rng(3)
    for k in range(start, start + ticks):
        a.dE[:] = rng.uniform(0.0, 0.05, size=32)
        if k % EVERY == OFFSET:
            a.dE[:4] += 3.0
        count = a.beat_count
        a.is_beat = False
        p.play(a, k / FPS, count)
        if a.is_beat:
            beats.append(k - LEAD)
        phases.append(p.phase_and_bpm(a)[0])
    return beats, phases


class TestBeatPlanner(unittest.TestCase):
    def test_no_beat_before_the_speakers(self):
        p, a = BeatPlanner(), _analyzer()
        beats, _ = _run(p, a, LEAD)
        self.assertEqual(beats, [])

    def test_one_beat_on_each_hit(self):
        p, a = BeatPlanner(), _analyzer()
        beats, _ = _run(p, a, 1200)
        hits = [k for k in range(200, 900) if k % EVERY == OFFSET]
        played = [b for b in beats if 200 <= b < 900]
        self.assertEqual(played, hits)
        self.assertEqual(a.beat_count, len(beats))

    def test_phase_stays_in_range(self):
        p, a = BeatPlanner(), _analyzer()
        _, phases = _run(p, a, 900)
        self.assertGreaterEqual(min(phases), 0.0)
        self.assertLess(max(phases), 1.0)
        self.assertTrue(p.playing)

    def test_reset_forgets_everything(self):
        p, a = BeatPlanner(), _analyzer()
        _run(p, a, 900)
        p.reset()
        a.beat_count = 0
        self.assertFalse(p.playing)
        beats, _ = _run(p, a, LEAD, start=900)
        self.assertEqual(beats, [])

    def test_disabled_planner_changes_nothing(self):
        p, a = BeatPlanner(enabled=False), _analyzer()
        a.beat_count, a.is_beat = 5, True
        p.play(a, 1.0, 4)
        self.assertEqual((a.beat_count, a.is_beat), (5, True))
        self.assertEqual(p.phase_and_bpm(a), (0.25, 120.0))

    def test_axiom_02_a_tick_allocates_nothing(self):
        p, a = BeatPlanner(), _analyzer()
        _run(p, a, 1500)                                     # steady state: the rings are full
        rises = np.zeros(32)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(1500, 2100):
            rises.fill(0.01)
            if k % EVERY == OFFSET:
                rises[:4] += 3.0
            a.dE = rises
            p.play(a, k / FPS, a.beat_count)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "BeatPlanner.py" in s.traceback[0].filename]
        grown = sum(s.size_diff for s in stats if s.size_diff > 0)
        self.assertLess(grown, 1024, "\n".join(str(s) for s in stats))


class TestDoubledSlowSongs(unittest.TestCase):
    """Since 2026-12-09 (run 2026-12-09_slow_beats): hits every 20 ticks (180 BPM), every other one with hats. While the
    tempo judge says "half", only the hits with hats are played; without it, all of them."""

    def _run(self, half, ticks=2400, p=None, even=(3.0, 0.0), odd=(3.0, 2.0)):
        """`even`, `odd`: the rise per low band and per high band of every other hit."""
        p = p or BeatPlanner()
        a = _analyzer()
        a.bpm = 180.0
        a._octave = SimpleNamespace(half=half)
        played = []
        for k in range(ticks):
            a.dE[:] = 0.01
            if k % 20 == 7:
                low, high = odd if (k // 20) % 2 == 1 else even
                a.dE[:4] += low
                a.dE[20:] += high
            a.is_beat = False
            p.play(a, k / FPS, a.beat_count)
            if a.is_beat:
                played.append(k - LEAD)
        return [b for b in played if b > 60 * 25]          # after the judge's share has passed one half

    def test_judged_doubled_plays_the_half_with_the_hats(self):
        played = self._run(True)
        self.assertGreater(len(played), 10)
        self.assertTrue(all((b // 20) % 2 == 1 for b in played), played)

    def test_the_kick_breaks_a_near_tie_of_the_hats(self):
        # run 2026-12-09_beat_misses: twice the kick and 10% less hats, the even hits win (hats alone chose the odd)
        played = self._run(True, even=(6.0, 1.0), odd=(3.0, 1.1))
        self.assertGreater(len(played), 10)
        self.assertTrue(all((b // 20) % 2 == 0 for b in played), played)

    def test_much_louder_hats_win_over_a_slightly_louder_kick(self):
        played = self._run(True, even=(6.0, 0.3), odd=(5.0, 3.0))
        self.assertGreater(len(played), 10)
        self.assertTrue(all((b // 20) % 2 == 1 for b in played), played)

    def test_not_judged_doubled_plays_every_hit(self):
        played = self._run(False)
        self.assertTrue(any((b // 20) % 2 == 0 for b in played))
        self.assertTrue(any((b // 20) % 2 == 1 for b in played))

    def test_axiom_02_halving_allocates_nothing(self):
        p = BeatPlanner()
        self._run(True, 2400, p)
        a = _analyzer()
        a.bpm = 180.0
        a._octave = SimpleNamespace(half=True)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(2400, 3000):
            a.dE[:] = 0.01
            if k % 20 == 7:
                a.dE[:4] += 3.0
            p.play(a, k / FPS, a.beat_count)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "BeatPlanner.py" in s.traceback[0].filename]
        self.assertLess(sum(s.size_diff for s in stats if s.size_diff > 0), 1024, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
