"""How the scoreboard grades `chord`: over the whole song, as plain major / minor chords, checked only where two tools agree."""
import unittest

import numpy as np

from research.scoreboard import grade
from research.scoreboard.scoreboard import SPEC, grade_signal

SIG = next(s for s in SPEC["signals"] if s["name"] == "chord")


def graded(said, items, second):
    truth = {"beats": [], "chords": {"items": items, "second": second}}
    return grade_signal(SIG, np.zeros(1), truth, {"loud_db": np.zeros(200)}, 60.0, chord=np.array(said))


class TestChordGrading(unittest.TestCase):
    def test_a_richer_chord_counts_as_its_major_or_minor_one(self):
        self.assertEqual([grade.plain_chord(c) for c in ("G#:7", "D:min7", "A:sus4", "B:hdim7", "X", "N", "C")], ["G#", "D:min", "A", "B:min", "N", "N", "C"])

    def test_the_whole_song_counts_not_its_first_instant(self):
        items = [[0.0, 5.0, "C:7"], [5.0, 10.0, "D:min"]]
        out = graded(["C"] * 600, items, items)
        self.assertAlmostEqual(out["all"], 0.5)
        self.assertAlmostEqual(out["checked"], 0.5)

    def test_checked_only_where_the_two_tools_agree(self):
        items, second = [[0.0, 5.0, "C"], [5.0, 10.0, "D:min"]], [[0.0, 10.0, "C"]]
        self.assertAlmostEqual(graded(["C"] * 600, items, second)["checked"], 1.0)
        self.assertTrue(np.isnan(graded(["C"] * 600, items, [])["checked"]))


class TestPromotedCandidate(unittest.TestCase):
    def test_the_lab_class_adds_nothing_to_the_main_analyzer(self):
        """Promoted on 2026-12-28 into music/ChordSignal.py, tested in tests/test_chord_signal.py."""
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.ChordNetAudioAnalyzer import ChordNetAudioAnalyzer

        self.assertTrue(issubclass(ChordNetAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(ChordNetAudioAnalyzer) if not n.startswith("_")], [])


if __name__ == "__main__":
    unittest.main()
