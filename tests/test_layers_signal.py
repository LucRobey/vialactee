"""music/LayersSignal.py, the `other_present` and `layers` slots (contract section 6): the limits, the count, None until the speakers play or while a
family is unknown, forgets on reset, no array per tick (AXIOM-02). How often they are right is measured on the 20 songs (research/scoreboard)."""
import tracemalloc
import types
import unittest

from music.LayersSignal import OFF, ON, LayersSignal


def play(signal, levels, lookahead=0.0, drums=True, bass=True, vocal=False):
    out = []
    for i, level in enumerate(levels):
        now = i / 60.0
        record = types.SimpleNamespace(loudness=0.5 if now >= lookahead else None, drums_present=drums, bass_present=bass, vocal_present=vocal,
                                       other_present=None, layers=None)
        signal.update(now, 1.0 / 60.0, level, record)
        out.append((record.other_present, record.layers))
    return out


class TestLayersSignal(unittest.TestCase):
    def test_the_limits_and_the_count(self):
        between = 0.5 * (ON + OFF)
        said = play(LayersSignal(0.0), [0.0] * 120 + [0.9] * 120 + [between] * 120 + [0.0] * 120)
        self.assertEqual([said[k] for k in (119, 239, 359, 479)], [(False, 2), (True, 3), (True, 3), (False, 2)])
        self.assertEqual(play(LayersSignal(0.0), [between] * 120)[-1], (False, 2))

    def test_none_until_the_speakers_play_or_a_family_is_unknown(self):
        said = play(LayersSignal(1.0), [0.9] * 180, lookahead=1.0)
        self.assertEqual(said[50], (None, None))
        self.assertEqual(said[-1], (True, 3))
        self.assertEqual(play(LayersSignal(0.0), [0.9] * 120, vocal=None)[-1], (True, None))

    def test_reset_forgets(self):
        signal = LayersSignal(0.0)
        first = play(signal, [0.9] * 90)
        signal.reset()
        self.assertEqual(play(signal, [0.9] * 90), first)

    def test_no_array_per_tick(self):
        signal = LayersSignal(1.0)
        play(signal, [0.9] * 300)
        signal.reset()
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        play(signal, [0.9] * 300)
        grown = sum(d.size_diff for d in tracemalloc.take_snapshot().compare_to(before, "filename") if "LayersSignal.py" in d.traceback[0].filename)
        tracemalloc.stop()
        self.assertLess(grown, 4096)


if __name__ == "__main__":
    unittest.main()
