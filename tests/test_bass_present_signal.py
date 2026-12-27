"""music/BassPresentSignal.py, the `bass_present` slot (contract section 6): yes on a held level, steady between the two limits, None until the speakers
play, forgets on reset, no array per tick (AXIOM-02). How well it hears a bass is measured on the 20 songs (research/scoreboard)."""
import tracemalloc
import unittest

from music.BassPresentSignal import OFF, ON, BassPresentSignal

FPS = 60


def play(signal, lookahead, levels):
    class Record:
        bass_present = None
        loudness = None

    rec, out = Record(), []
    for k, v in enumerate(levels):
        rec.loudness = 0.5 if k >= int(lookahead * FPS) else None
        signal.update(k / FPS, 1 / FPS, v, rec)
        out.append(rec.bass_present)
    return out


class TestBassPresentSignal(unittest.TestCase):
    def test_it_follows_the_bass_and_stays_put_in_between(self):
        middle = 0.5 * (ON + OFF)
        levels = [0.1] * 120 + [middle] * 120 + [0.8] * 120 + [middle] * 120 + [0.1] * 120
        for lookahead in (0.0, 1.0):
            signal, d = BassPresentSignal(lookahead), int(lookahead * FPS)
            out = play(signal, lookahead, levels + [0.1] * d)
            self.assertTrue(all(v is None for v in out[: max(0, d - 1)]))
            at = [out[k + d] for k in (90, 210, 330, 450, 599)]        # the answer comes up to 0.3 s before the speakers
            self.assertEqual(at, [False, False, True, True, False])
            signal.reset()
            self.assertEqual(play(signal, lookahead, levels + [0.1] * d), out)

    def test_no_array_per_tick(self):
        signal = BassPresentSignal(1.0)
        play(signal, 1.0, [0.5] * 300)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        play(signal, 0.0, [0.5] * 300)
        grown = sum(d.size_diff for d in tracemalloc.take_snapshot().compare_to(before, "filename") if "BassPresentSignal.py" in d.traceback[0].filename)
        tracemalloc.stop()
        self.assertLess(grown, 4096)


if __name__ == "__main__":
    unittest.main()
