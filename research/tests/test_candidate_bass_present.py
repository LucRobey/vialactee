"""Candidate `bass_present` (run 2026-12-27_bass_present_simple): yes on a held level, steady between the two thresholds, None until the speakers play, forgets on reset."""
import unittest

from research.experiments.models.BassPresentAudioAnalyzer import OFF, ON, BassPresent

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


class TestBassPresent(unittest.TestCase):
    def test_it_follows_the_bass_and_stays_put_in_between(self):
        middle = 0.5 * (ON + OFF)
        levels = [0.1] * 120 + [middle] * 120 + [0.8] * 120 + [middle] * 120 + [0.1] * 120
        for lookahead in (0.0, 1.0):
            signal, d = BassPresent(lookahead), int(lookahead * FPS)
            out = play(signal, lookahead, levels + [0.1] * d)
            self.assertTrue(all(v is None for v in out[: max(0, d - 1)]))
            at = [out[k + d] for k in (90, 210, 330, 450, 599)]        # the answer comes up to 0.3 s before the speakers
            self.assertEqual(at, [False, False, True, True, False])
            signal.reset()
            self.assertEqual(play(signal, lookahead, levels + [0.1] * d), out)


if __name__ == "__main__":
    unittest.main()
