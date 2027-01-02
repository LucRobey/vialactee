"""
tests/test_bar_position_signal.py
music/BarPositionSignal.py: the `bar_position` slot (docs/contracts/music_analyzer_contract.md section 6).

Driven with scripted band rises, band levels and flywheel beats, so the rule is checked without any audio: a beat
every 30 ticks, a kick on beats 1 and 3, a snare on 2 and 4, and a new chord on every beat 1. The slot waits for the
speakers, then gives the music's own position at speaker time, stays a whole number from 0 to 4, forgets everything
on reset, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import unittest
from unittest import mock

import numpy as np

from music.BarPositionSignal import W_HABIT as HABIT_WEIGHT
from music.BarPositionSignal import BarPositionSignal
from music.MusicSignals import MusicSignals

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)
EVERY = 30                                   # 120 BPM
NOTES = np.array([[1.0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0], [0, 0, 1.0, 0, 0, 1, 0, 0, 0, 1, 0, 0]])     # two chords
CHORDS = np.random.default_rng(7).uniform(0.05, 1.0, size=(4, 32))


def _inputs(m: int):
    """Band rises and levels of the music at entry m (arrival time)."""
    rises = np.zeros(32)
    beat, on = divmod(m, EVERY)
    pos = beat % 4                                       # 0 = beat 1
    if on == 0:
        if pos in (0, 2):
            rises[0:4] = 50.0                            # kick
        else:
            rises[8:20] = 20.0                           # snare
            rises[20:32] = 10.0
    levels = CHORDS[(beat // 4) % 4].copy()              # the chord changes with each bar
    return rises, levels


def _run(seconds, bp=None, sig=None, start=0):
    bp = bp or BarPositionSignal(LOOKAHEAD)
    sig = sig or MusicSignals()
    seen = []
    for k in range(start, start + int(seconds * FPS)):
        rises, levels = _inputs(k)
        phase = (k % EVERY) / EVERY
        bp.update(k / FPS, 1.0 / FPS, rises, levels, k % EVERY == 0, phase, 120.0, sig)
        seen.append(sig.bar_position)
    return seen, bp, sig


class TestBarPositionSignal(unittest.TestCase):
    def test_slot_waits_until_the_music_reaches_the_speakers(self):
        seen, _, _ = _run(2.0)
        self.assertTrue(all(v is None for v in seen[:LEAD - 1]))
        self.assertIsNotNone(seen[LEAD + 1])

    def test_gives_the_position_of_the_music_at_speaker_time(self):
        seen, _, _ = _run(30.0)
        right = total = 0
        for k in range(15 * FPS, 30 * FPS, EVERY):          # each beat, once the count is found
            music_beat = (k - LEAD) // EVERY
            total += 1
            right += seen[k] == music_beat % 4 + 1
        self.assertGreater(right / total, 0.9)

    def test_counts_the_bar_with_live_sound(self):
        seen, bp, _ = _run(30.0, bp=BarPositionSignal(0.0))       # no look-ahead: beats wait until they can be measured
        beats = range(15 * FPS, 30 * FPS, EVERY)
        self.assertGreater(sum(seen[k + 5] == (k // EVERY) % 4 + 1 for k in beats) / len(beats), 0.9)
        self.assertLessEqual(len(bp._waiting), 3)
        bp.reset()
        self.assertEqual(bp._waiting, [])

    def test_switches_just_before_the_beat(self):
        seen, _, _ = _run(20.0)
        k = 18 * FPS                                        # a beat tick
        self.assertEqual(seen[k - 2], seen[k])              # already the new position 2 ticks before
        self.assertNotEqual(seen[k - 5], seen[k])

    def test_values_are_whole_positions_from_zero_to_four(self):
        seen, _, _ = _run(10.0)
        self.assertTrue(set(v for v in seen if v is not None) <= {0, 1, 2, 3, 4})

    def test_reset_forgets_everything(self):
        _, bp, sig = _run(5.0)
        bp.reset()
        sig.clear()
        seen, _, _ = _run(0.5, bp=bp, sig=sig, start=300)
        self.assertTrue(all(v is None for v in seen))

    def test_a_bright_hit_with_a_kick_is_not_a_snare(self):
        """The same middle and treble hit speaks for 2 and 4 alone, and for 1 and 3 with a strong low hit."""
        _, bp, _ = _run(10.0)
        bp._notes = -1.0
        for z in bp._z:
            z.m, z.v, z.n = 0.0, 1.0, 100
        bp._feat[:] = (0.0, 1.0, 1.0, 0.0)              # low, mid, high, change of sound
        bp._evidence()
        self.assertGreater(bp._e[1], bp._e[2])
        bp._feat[:] = (3.0, 1.0, 1.0, 0.0)
        bp._evidence()
        self.assertLess(bp._e[1], bp._e[2])

    def test_the_habit_carries_the_count_through_a_misleading_passage(self):
        """Four bars whose snare falls on 1 and 3 while the bars go on: the count holds with the habit, not without."""
        def right(weight):
            bp, sig, ok = BarPositionSignal(LOOKAHEAD), MusicSignals(), []
            with mock.patch("music.BarPositionSignal.W_HABIT", weight):
                for k in range(72 * FPS):
                    rises, levels = _inputs(k)
                    if 120 <= k // EVERY < 136:
                        rises, _ = _inputs(k + EVERY)
                    bp.update(k / FPS, 1.0 / FPS, rises, levels, k % EVERY == 0, (k % EVERY) / EVERY, 120.0, sig)
                    if k >= 61 * FPS and k % EVERY == 0:
                        ok.append(sig.bar_position == ((k - LEAD) // EVERY) % 4 + 1)
            return float(np.mean(ok)), bp
        with_habit, bp = right(HABIT_WEIGHT)
        self.assertGreater(with_habit, right(0.0)[0])
        self.assertGreater(float(np.abs(bp._H).max()), 0.0)
        bp.reset()
        self.assertEqual(float(np.abs(bp._H).max()), 0.0)

    def test_doubled_beats_counted_in_eights(self):
        """Our beats every 15 ticks (twice the music's): with `half` set, each position spans two of them."""
        bp, sig = BarPositionSignal(LOOKAHEAD), MusicSignals()
        bp.half = True
        half = EVERY // 2
        seen = []
        for k in range(30 * FPS):
            rises, levels = _inputs(k)
            bp.update(k / FPS, 1.0 / FPS, rises, levels, k % half == 0, (k % half) / half, 240.0, sig)
            seen.append(sig.bar_position)
        right = total = 0
        for k in range(15 * FPS, 30 * FPS, EVERY):          # each true beat
            total += 1
            right += seen[k] == ((k - LEAD) // EVERY) % 4 + 1
        self.assertGreater(right / total, 0.9)

    def _plain(self, notes_of, seconds=40):
        """The drums do not tell 1 from 3 and the spectrum never changes: only the notes can. Positions at speaker
        time, as (beat of the music, position shown)."""
        lookahead = 5                                       # as on the installation: the two beats after are heard
        bp, sig, out = BarPositionSignal(lookahead), MusicSignals(), []
        for k in range(seconds * FPS):
            rises, _ = _inputs(k)
            notes = notes_of(k // EVERY)
            bp.update(k / FPS, 1.0 / FPS, rises, np.ones(32), k % EVERY == 0, (k % EVERY) / EVERY, 120.0, sig, notes)
            if k % EVERY == 0 and k > 20 * FPS:
                out.append(((k - lookahead * FPS) // EVERY, sig.bar_position))
        return out, bp

    def test_new_notes_place_the_first_beat(self):
        for shift in (0, 2):                                # the chord changes on music beats 0 mod 4, then 2 mod 4
            out, _ = self._plain(lambda b: NOTES[((b - shift) // 4) % 2])
            right = [pos == (b - shift) % 4 + 1 for b, pos in out]
            self.assertGreater(np.mean(right), 0.9, f"chord change {shift} beats in")

    def test_silent_notes_give_no_nan(self):
        out, bp = self._plain(lambda b: np.zeros(12), seconds=25)
        self.assertTrue(np.all(np.isfinite(bp._S)))
        self.assertTrue({p for _, p in out} <= {0, 1, 2, 3, 4})

    def test_notes_are_optional_and_forgotten_on_reset(self):
        out, bp = self._plain(lambda b: None, seconds=25)
        self.assertTrue({p for _, p in out} <= {0, 1, 2, 3, 4})
        _, bp = self._plain(lambda b: NOTES[(b // 4) % 2], seconds=25)
        bp.reset()
        self.assertEqual(float(np.abs(bp._nrun).sum()), 0.0)
        self.assertEqual(bp._nz.n, 0)

    def test_axiom_02_a_tick_allocates_nothing(self):
        _, bp, sig = _run(6.0, bp=BarPositionSignal(2.0))   # steady state: the ring is full
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(360, 960):
            rises, levels = _inputs(k)
            bp.half = k >= 660                              # both counts shown in turn
            bp.update(k / FPS, 1.0 / FPS, rises, levels, k % EVERY == 0, (k % EVERY) / EVERY, 120.0, sig,
                      NOTES[(k // (4 * EVERY)) % 2])
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "BarPositionSignal.py" in s.traceback[0].filename]
        grown = sum(s.size_diff for s in stats if s.size_diff > 0)
        # loop integers of the look-ahead come and go (0 to 2.5 kB, not growing with the ticks): the limit is above them
        self.assertLess(grown, 4096, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
