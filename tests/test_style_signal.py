"""music/StyleSignal.py, the `style` slot (contract section 6): the answers of the network made steady, None without its file, same result
whatever the pace, forgets on reset. The network itself is replaced here; the real one is tried only where its file is."""
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from music import StyleSignal as S

NOISE = 0.1 * np.random.default_rng(0).standard_normal(735 * 400 + 4096)
SILENCE = np.zeros(4096)
TICKS = 123                                                  # one answer: 2.048 s


def style(*names):
    """What the network would say of a song of these styles."""
    with np.load(S.RULE) as z:
        family, w = z["family"], z["w"]
    p = np.full(400, 1e-4, np.float32)
    for n in names:
        i = S.STYLES.index(n)
        pick = np.flatnonzero(family == i) if i not in (2, 3) else np.flatnonzero((family == 2) & ((w > 0.05) if i == 3 else (w < -0.05)))
        p[pick[:12]] = 0.5
    return p


class TestStyleSignal(unittest.TestCase):
    def setUp(self):
        self.file = Path(tempfile.mkdtemp()) / "network.onnx"
        self.file.write_bytes(b"x")
        self.says = style("rock and roll")
        patch = mock.patch.object(S, "_ask", lambda path, rows: self.says)
        patch.start()
        self.addCleanup(patch.stop)

    def make(self, lookahead=0.0, path=None):
        self.sound, self.record = types.SimpleNamespace(latest_audio=None), types.SimpleNamespace(style=None)
        return S.StyleSignal(self.sound, lookahead, path or self.file)

    def play(self, signal, seconds, quiet=False):
        out = []
        for _ in range(round(seconds * 60)):
            k = signal._ticks % 400 * 735
            self.sound.latest_audio = SILENCE if quiet else NOISE[k:k + 4096]
            signal.update(self.record)
            out.append(self.record.style)
        return out

    def first(self, out, name):
        return out.index(name) / 60 if name in out else None

    def test_ten_seconds_then_an_answer(self):
        out = self.play(self.make(), 20)
        self.assertTrue(10.0 < self.first(out, "rock and roll") < 11.5)
        self.assertEqual(set(out), {None, "rock and roll"})

    def test_techno_and_electro_are_told_apart(self):
        for name in ("electro", "techno", "other", "pop"):
            self.says = style(name)
            self.assertEqual(self.play(self.make(), 12)[-1], name)

    def test_one_odd_answer_changes_nothing(self):
        signal = self.make()
        self.play(signal, 40)
        self.says = style("other")
        self.play(signal, 2.05)
        self.says = style("rock and roll")
        self.assertEqual(set(self.play(signal, 20)), {"rock and roll"})

    def test_a_new_song_is_noticed_soon_even_after_a_long_one(self):
        for silence in (0.0, 1.0):
            signal = self.make()
            self.play(signal, 200)
            self.says = style("electro")
            self.play(signal, silence, quiet=True)
            self.assertLess(self.first(self.play(signal, 30), "electro"), 11.0)
            self.says = style("rock and roll")

    def test_a_pause_keeps_the_last_style(self):
        signal = self.make()
        self.play(signal, 30)
        self.says = style("other")
        self.assertEqual(set(self.play(signal, 60, quiet=True)[5 * 60:]), {"rock and roll"})

    def test_with_a_look_ahead_it_waits_for_the_speakers(self):
        now, later = (self.first(self.play(self.make(s), 20), "rock and roll") for s in (0.0, 5.0))
        self.assertAlmostEqual(later - now, 4.5, delta=0.1)      # live, the answer itself is 0.5 s late

    def test_reset_forgets(self):
        signal = self.make()
        self.play(signal, 30)
        signal.reset()
        self.assertEqual(set(self.play(signal, 9)), {None})

    def test_without_the_file_it_stays_empty(self):
        self.assertEqual(set(self.play(self.make(path=self.file.with_name("none")), 15)), {None})

    def test_a_network_that_fails_is_dropped_once(self):
        with mock.patch.object(S, "_ask", mock.Mock(side_effect=ImportError("no onnxruntime"))) as ask, self.assertLogs(S.logger, "WARNING") as log:
            self.assertEqual(set(self.play(self.make(), 15)), {None})
        self.assertEqual((ask.call_count, len(log.output)), (1, 1))

    def test_live_sound_never_waits_for_a_slow_network(self):
        signal = self.make()
        self.play(signal, 2.1)
        signal._waiting, signal._ask_time = S.Future(), signal._ask_time - 10.0      # asked long ago, still no answer
        self.play(signal, 3)
        self.assertEqual(signal._answers, 0)

    @unittest.skipUnless(S.NETWORK.is_file(), "the network file is not on this computer: python tools/get_style_network.py")
    def test_the_real_network_answers(self):
        mock.patch.stopall()
        p = S._ask(str(S.NETWORK), np.zeros((128, 96), np.float32))
        self.assertEqual(p.shape, (400,))
        self.assertTrue((p >= 0).all() and (p <= 1).all())


if __name__ == "__main__":
    unittest.main()
