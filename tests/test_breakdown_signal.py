"""
music/BreakdownSignal.py: the `breakdown` slot of the truth-mirrored record (contract section 6).

Driven with scripted kick times: it turns on where steady kicks stop and off where they return, a stray kick does not
hide it, short gaps and silence are not breakdowns, the slot waits for the speakers, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import unittest

import numpy as np

from music.BreakdownSignal import GAP_S, KEEP, BreakdownSignal
from music.MusicSignals import MusicSignals

FPS = 60
LOOKAHEAD = 5.0


class _Kicks:
    """Stands in for BandKickSignals: kick i becomes known when the audio holding it arrives."""

    def __init__(self, times):
        self.times, self.now = sorted(times), 0.0

    @property
    def kick_count(self):
        return int(np.searchsorted(self.times, self.now, side="right"))

    def kick_time(self, i):
        return float(self.times[i])


def _run(times, seconds, lookahead=LOOKAHEAD, loudness=lambda s: 0.5):
    """Returns the slot at each tick, indexed by the instant the speakers play (s = tick / FPS)."""
    kicks, record, signal, seen = _Kicks(times), MusicSignals(), BreakdownSignal(lookahead), []
    lead = int(lookahead * FPS)
    for k in range(int(seconds * FPS) + lead):
        kicks.now = k / FPS
        if k >= lead:
            record.loudness = loudness((k - lead) / FPS)
        signal.update(k / FPS, 1.0 / FPS, kicks, record)
        if k >= lead:
            seen.append(record.breakdown)
        else:
            assert record.breakdown is None
    return seen, record, signal, kicks


def _beat(a, b):
    return list(np.arange(a, b, 0.5))


class TestBreakdownSignal(unittest.TestCase):
    def test_on_where_the_kick_stops_and_off_where_it_returns(self):
        seen, record, _, _ = _run(_beat(1, 20) + _beat(30, 45), 40)
        on = np.flatnonzero(seen) / FPS
        self.assertAlmostEqual(on[0], 19.5, delta=0.05)
        self.assertAlmostEqual(on[-1], 30.0, delta=0.05)
        self.assertEqual(len(on), int(round((on[-1] - on[0]) * FPS)) + 1)               # one stretch, no flicker
        self.assertEqual([n for n, v in record.as_dict().items() if v is not None], ["breakdown", "loudness"])

    def test_a_stray_kick_does_not_hide_it(self):
        seen, _, _, _ = _run(_beat(1, 20) + [24.8] + _beat(30, 45), 40)
        self.assertTrue(all(seen[int(20 * FPS):int(29.5 * FPS)]))

    def test_a_gap_shorter_than_the_limit_is_not_one(self):
        seen, _, _, _ = _run(_beat(1, 20) + _beat(19.5 + GAP_S - 0.5, 40), 35)
        self.assertFalse(any(seen))

    def test_an_intro_without_kick_and_silence_are_not_one(self):
        self.assertFalse(any(_run(_beat(12, 30), 25)[0]))
        seen, _, _, _ = _run(_beat(1, 20), 40, loudness=lambda s: 0.0 if s > 30 else 0.5)
        self.assertTrue(seen[25 * FPS])
        self.assertFalse(any(seen[int(30.1 * FPS):]))

    def test_without_look_ahead_it_waits_for_the_gap(self):
        seen, _, _, _ = _run(_beat(1, 20) + _beat(30, 45), 40, lookahead=0.0)
        self.assertAlmostEqual(np.flatnonzero(seen)[0] / FPS, 19.5 + GAP_S, delta=0.05)

    def test_reset_forgets_the_kicks(self):
        _, record, signal, kicks = _run(_beat(1, 20), 30)
        self.assertTrue(record.breakdown)
        signal.reset()
        kicks.times = []
        signal.update(36.0, 1.0 / FPS, kicks, record)
        self.assertFalse(record.breakdown)

    def test_a_long_song_keeps_working_past_the_memory(self):
        end = 1 + 0.5 * (KEEP + 100)
        seen, _, _, _ = _run(_beat(1, end), end + 8)
        self.assertFalse(any(seen[:int((end - 1) * FPS)]))
        self.assertTrue(seen[-1])

    def test_axiom_02_a_tick_allocates_nothing(self):
        _, record, signal, kicks = _run(_beat(1, 80), 20)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(25 * FPS, 60 * FPS):
            kicks.now = k / FPS
            signal.update(k / FPS, 1.0 / FPS, kicks, record)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "BreakdownSignal.py" in s.traceback[0].filename]
        self.assertLess(sum(s.size_diff for s in stats if s.size_diff > 0), 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
