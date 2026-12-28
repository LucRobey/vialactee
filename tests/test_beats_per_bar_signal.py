"""music/BeatsPerBarSignal.py, the `beats_per_bar` slot (contract section 6): 3 when the accents repeat every three beats, 4 otherwise, back to 4
for a new song; None until the speakers play, forgets on reset. How often it is right is measured in research/scoreboard."""
import types
import unittest

import numpy as np

from music.BeatsPerBarSignal import FIRST, STOP_S, BeatsPerBarSignal, Meter


def beats(count, n, seed=0):
    rng = np.random.default_rng(seed)
    strong = (np.arange(n) % count == 0)[:, None]
    return np.abs(rng.normal(0.0, 0.4, (n, 5)) + strong * 2.0)


class TestMeter(unittest.TestCase):
    def said(self, meter, rows):
        out = []
        for row in rows:
            meter.beat(row)
            out.append(meter.beats)
        return out

    def test_three_and_four(self):
        three = self.said(Meter(), beats(3, 120))
        self.assertEqual(set(three[:FIRST - 1]), {4})
        self.assertEqual(set(three[FIRST + 8:]), {3})
        for count in (2, 4, 8):
            self.assertEqual(set(self.said(Meter(), beats(count, 200))), {4})

    def test_it_changes_with_the_music_and_forgets_a_song(self):
        meter = Meter()
        self.assertEqual(self.said(meter, beats(3, 120))[-1], 3)
        self.assertEqual(self.said(meter, beats(4, 200))[-1], 4)
        self.said(meter, beats(3, 200))
        meter.new_song()
        self.assertEqual(meter.beats, 4)

    def test_broken_or_flat_accents_are_safe(self):
        meter = Meter()
        self.assertEqual(set(self.said(meter, np.full((60, 5), np.nan))), {4})
        self.assertEqual(set(self.said(meter, np.zeros((60, 5)))), {4})
        rows = beats(3, 120)
        rows[:, 4] = -1.0                                            # the change of the notes is not known
        self.assertEqual(self.said(Meter(), rows)[-1], 3)


class Bars:
    """Stands for BarPositionSignal: one beat every half second."""

    def __init__(self, rows):
        self.rows, self.counted, self.beat_entry = rows, 0, -1

    def next(self):
        self.beat_entry = self.counted
        self.counted += 1

    def accents(self, entry):
        return tuple(self.rows[entry])


class TestSlot(unittest.TestCase):
    def test_the_slot(self):
        signal, bars, record = BeatsPerBarSignal(), Bars(beats(3, 200)), types.SimpleNamespace(bar_position=None, beats_per_bar=None)
        signal.update(0.0, bars, record)
        self.assertIsNone(record.beats_per_bar)
        record.bar_position, said, now = 1, [], 0.0
        for _ in range(100):
            bars.next()
            now += 0.5
            for tick in range(3):
                signal.update(now + tick / 60.0, bars, record)       # one beat counts once
            said.append(record.beats_per_bar)
        self.assertEqual((said[0], said[-1], signal.meter._n), (4, 3, 98))
        bars.next()
        signal.update(now + STOP_S + 1.0, bars, record)
        self.assertEqual(record.beats_per_bar, 4)
        signal.reset()
        self.assertEqual((signal.meter.beats, signal.meter._n), (4, 0))


if __name__ == "__main__":
    unittest.main()
