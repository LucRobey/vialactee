"""
music/VocalPresentSignal.py: the `vocal_present` slot (contract section 6).

The slot waits for the speakers and answers True or False, silence and a still chord are not a voice, the
score is the one of the formulas, the volume does not matter, a bad frame leaves no trace, reset
forgets everything, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import types
import unittest

import numpy as np

from music.MusicSignals import MusicSignals
from music.VocalPresentSignal import NET, THRESHOLD, VocalPresentSignal

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)
CHORD = 3000.0 * np.exp(-np.arange(32) / 8.0)
NOISE = np.random.default_rng(0).random((600, 32)) * 3000.0 + 1000.0


def _run(sound, ticks, lookahead=0.0, signal=None, record=None, first_tick=0):
    """sound(tick) gives the 32 bands; loudness is there once the speakers play, as in the analyzer."""
    record = record or MusicSignals()
    signal = signal or VocalPresentSignal(types.SimpleNamespace(multiband_fft_values=np.zeros(32)), lookahead)
    seen, scores = [], []
    for k in range(first_tick, first_tick + ticks):
        signal.ingestion.multiband_fft_values[:] = sound(k)
        if k >= lookahead * FPS:
            record.loudness = 0.5
        signal.update(k / FPS, 1.0 / FPS, record)
        seen.append(record.vocal_present)
        scores.append(signal.score)
    return seen, np.array(scores), signal, record


class TestVocalPresentSignal(unittest.TestCase):
    def test_it_waits_for_the_speakers_then_answers_yes_or_no(self):
        seen, _, _, record = _run(lambda k: CHORD, 4 * FPS, LOOKAHEAD)
        self.assertTrue(all(v is None for v in seen[:LEAD]))
        self.assertTrue(all(isinstance(v, bool) for v in seen[LEAD:]))
        self.assertEqual([n for n, v in record.as_dict().items() if v is not None], ["vocal_present", "loudness"])

    def test_silence_and_a_still_chord_are_not_a_voice(self):
        self.assertNotIn(True, _run(lambda k: 0.0, 600)[0])
        self.assertNotIn(True, _run(lambda k: CHORD, 600)[0])

    def test_the_answer_is_the_score_above_the_threshold(self):
        seen, scores, _, _ = _run(lambda k: NOISE[k % 600], 600)
        self.assertEqual(seen, [bool(s > THRESHOLD) for s in scores])

    def test_the_network_is_the_one_that_was_graded(self):
        """The plain formulas of the head of the file, written out, give the same score."""
        with np.load(NET) as d:
            n = {k: d[k].astype(float) for k in d.files}
        h, level, scores = np.zeros(48), None, []
        for k in range(0, 300, 3):
            b = NOISE[k:k + 3]
            now = np.log(b.mean() + 1.0)
            level = now if level is None else np.exp(-1 / 60) * level + (1 - np.exp(-1 / 60)) * now
            u = np.tanh(n["in_w"] @ ((np.log(b + 1.0).mean(0) - level - n["mean"]) / n["scale"]) + n["in_b"])
            a, c = (n["u_w"] @ u + n["u_b"]).reshape(3, 48), (n["h_w"] @ h + n["h_b"]).reshape(3, 48)
            r, z = 1 / (1 + np.exp(-(a[0] + c[0]))), 1 / (1 + np.exp(-(a[1] + c[1])))
            h = z * h + (1 - z) * np.tanh(a[2] + r * c[2])
            scores.append(n["out"] @ h + n["out_b"][0])
        np.testing.assert_allclose(_run(lambda k: NOISE[k], 300)[1][2::3], scores, atol=1e-6)

    def test_the_volume_does_not_matter(self):
        loud, soft = _run(lambda k: NOISE[k], 600)[1], _run(lambda k: NOISE[k] / 4.0, 600)[1]
        self.assertLess(np.abs(loud - soft).max(), 0.5)

    def test_a_bad_frame_leaves_no_trace(self):
        self.assertTrue(np.isfinite(_run(lambda k: np.nan if k == 100 else CHORD, 300)[1]).all())

    def test_reset_forgets_everything(self):
        _, first, signal, record = _run(lambda k: NOISE[k], 300, LOOKAHEAD)
        signal.reset()
        record.clear()
        seen, again, _, _ = _run(lambda k: NOISE[k], 300, LOOKAHEAD, signal, record)
        np.testing.assert_array_equal(first, again)
        self.assertTrue(all(v is None for v in seen[:30]))

    def test_without_a_front_end_it_is_never_filled(self):
        record, signal = MusicSignals(), VocalPresentSignal(None, 0.0)
        record.loudness = 0.5
        signal.update(0.0, 1.0 / FPS, record)
        self.assertIsNone(record.vocal_present)

    def test_axiom_02_a_tick_allocates_nothing(self):
        _, _, signal, record = _run(lambda k: NOISE[k % 600], 3 * FPS, LOOKAHEAD)
        tracemalloc.start()
        before = tracemalloc.take_snapshot()
        for k in range(3 * FPS, 8 * FPS):
            signal.update(k / FPS, 1.0 / FPS, record)
        after = tracemalloc.take_snapshot()
        tracemalloc.stop()
        stats = [s for s in after.compare_to(before, "lineno") if "VocalPresentSignal.py" in s.traceback[0].filename]
        self.assertLess(sum(s.size_diff for s in stats if s.size_diff > 0), 512, "\n".join(str(s) for s in stats))


if __name__ == "__main__":
    unittest.main()
