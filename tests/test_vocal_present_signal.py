"""
music/VocalPresentSignal.py and the `note_bands` of music/AudioIngestion.py: the `vocal_present` slot (contract section 6).

The slot waits for the speakers and answers True or False, silence and a still chord are not a voice, the
score is the mean of the two networks written out from the formulas, the ears vote with two limits, the volume does not matter, a bad frame leaves no trace, reset
forgets everything, and a tick allocates nothing (AXIOM-02).
"""
import tracemalloc
import types
import unittest

import numpy as np

from music.AudioIngestion import AudioIngestion
from music.FamilyEar import STRICT, FamilyEar
from music.MusicSignals import MusicSignals
from music.VocalPresentSignal import NET, NOTES_NET, OFF, ON, THRESHOLD, VocalPresentSignal

FPS = 60
LOOKAHEAD = 1.0
LEAD = int(LOOKAHEAD * FPS)
CHORD = 3000.0 * np.exp(-np.arange(32) / 8.0)
NOISE = np.random.default_rng(0).random((600, 32)) * 3000.0 + 1000.0


HEARD = np.random.default_rng(1).random((600, 120)) * 300.0 + 100.0


def _front():
    return types.SimpleNamespace(multiband_fft_values=np.zeros(32), note_bands=np.zeros(120))


def _memory(n, x, h):
    """One step of the memory, from the head of the file: the score and the new memory."""
    u = np.tanh(n["in_w"] @ x + n["in_b"])
    a, c = (n["u_w"] @ u + n["u_b"]).reshape(3, 48), (n["h_w"] @ h + n["h_b"]).reshape(3, 48)
    r, z = 1 / (1 + np.exp(-(a[0] + c[0]))), 1 / (1 + np.exp(-(a[1] + c[1])))
    h = z * h + (1 - z) * np.tanh(a[2] + r * c[2])
    return n["out"] @ h + n["out_b"][0], h


def _patterns(w, b, last, best):
    """F1 or F2 with plain loops; last = steps x bands x channels."""
    pad = w.shape[3] // 2
    x = np.pad(last, ((0, 0), (pad, pad), (0, 0)))
    y = np.array([[np.sum(f * x[:, p:p + w.shape[3]].transpose(2, 0, 1)) for f in w] for p in range(last.shape[1])]) + b
    return np.maximum(y, 0.0).reshape(-1, best, len(w)).max(1)


def _run(sound, ticks, lookahead=0.0, signal=None, record=None, first_tick=0):
    """sound(tick) gives the 32 bands, or both lists of bands; loudness is there once the speakers play, as in the analyzer."""
    record = record or MusicSignals()
    signal = signal or VocalPresentSignal(_front(), lookahead)
    seen, scores = [], []
    for k in range(first_tick, first_tick + ticks):
        wide, notes = sound(k) if isinstance(sound(k), tuple) else (sound(k), np.resize(sound(k), 120))
        signal.ingestion.multiband_fft_values[:], signal.ingestion.note_bands[:] = wide, notes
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

    def test_the_ears_vote_with_two_limits(self):
        front = types.SimpleNamespace(multiband_fft_values=np.zeros(32), note_bands=np.zeros(120), bass_powers=np.zeros(11))
        ears = [types.SimpleNamespace(available=True, voice_level=0.0, out=np.zeros(5)) for _ in range(2)]
        signal, record, rng, held = VocalPresentSignal(front, 0.0, tuple(ears)), MusicSignals(), np.random.default_rng(2), 0
        record.loudness = 0.5
        for k in range(1200):
            if k % 3 == 0:
                ears[0].voice_level, ears[1].voice_level, ears[1].out[1] = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(0, 14)
            front.multiband_fft_values[:], front.note_bands[:] = NOISE[k % 600], HEARD[k % 600]
            before = signal.on
            signal.update(k / FPS, 1.0 / FPS, record)
            if signal.stepped:
                vote = (2 * signal.score + ears[1].out[1] + 10 * ((ears[0].voice_level + ears[1].voice_level) / 2 - 0.3)) / 3
                self.assertEqual(signal.on, bool(vote > (OFF if before else ON)))
                held += before and OFF < vote <= ON
            self.assertIs(record.vocal_present, bool(signal.on))
        self.assertGreater(held, 0)                                             # the lower limit has been used

    def test_ears_that_cannot_hear_do_not_vote(self):
        front = _front()                                                        # no `bass_powers`
        self.assertIsNone(VocalPresentSignal(front, 0.0, (FamilyEar(front), FamilyEar(front, STRICT)))._ears)

    def test_the_networks_are_the_ones_that_were_graded(self):
        """The plain formulas of the head of the file, written out, give the same score."""
        with np.load(NET) as d, np.load(NOTES_NET) as e:
            n, f = ({k: q[k].astype(float) for k in q.files} for q in (d, e))
        keep = np.exp(-1 / 60)
        h, g, level, fine_level, scores = np.zeros(48), np.zeros(48), None, None, []
        x3, y3 = np.zeros((3, 120, 1)), np.zeros((3, 40, 12))
        for k in range(0, 300, 3):
            b, c = NOISE[k:k + 3], np.log(HEARD[k:k + 3] + 1.0).mean(0)
            now, fine_now = np.log(b.mean() + 1.0), np.log(np.exp(c).mean())
            level = now if level is None else keep * level + (1 - keep) * now
            fine_level = fine_now if fine_level is None else keep * fine_level + (1 - keep) * fine_now
            wide, h = _memory(n, (np.log(b + 1.0).mean(0) - level - n["mean"]) / n["scale"], h)
            x3 = np.concatenate([x3[1:], ((c - fine_level - f["mean"]) / f["scale"])[None, :, None]])
            y3 = np.concatenate([y3[1:], _patterns(f["c1_w"], f["c1_b"], x3, 3)[None]])
            fine, g = _memory(f, _patterns(f["c2_w"], f["c2_b"], y3, 4).T.reshape(-1), g)
            scores.append((wide + fine) / 2)
        np.testing.assert_allclose(_run(lambda k: (NOISE[k], HEARD[k]), 300)[1][2::3], scores, atol=1e-6)

    def test_the_front_end_gives_quarter_tones(self):
        """A pure note is loudest in its own fine band, in proportion to its level, and the array is filled in place."""
        front, t = AudioIngestion({}), np.arange(4096) / 44100.0
        kept = front.note_bands
        for band in (60, 80, 100):                                              # above 1 kHz a quarter tone is wide enough
            freq = 180.0 * 2.0 ** ((band + 1) / 24.0)
            front.process_raw_audio(0.1 * np.sin(2 * np.pi * freq * t))
            soft = kept.copy()
            self.assertEqual(int(soft.argmax()), band)
            front.process_raw_audio(0.2 * np.sin(2 * np.pi * freq * t))
            np.testing.assert_allclose(kept, 2.0 * soft)
        self.assertIs(front.note_bands, kept)
        self.assertTrue(VocalPresentSignal(front, 0.0).available)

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
        for front in (None, types.SimpleNamespace(multiband_fft_values=np.zeros(32))):      # nothing, or no fine bands
            record, signal = MusicSignals(), VocalPresentSignal(front, 0.0)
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
