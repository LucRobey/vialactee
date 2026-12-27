"""How the scoreboard grades `chord`: over the whole song, as plain major / minor chords, checked only where two tools agree. Also the candidate's list of chords."""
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


class TestChordCandidate(unittest.TestCase):
    def test_moving_the_music_by_a_semitone_moves_the_chord_by_a_semitone(self):
        from research.experiments.models.ChordNetAudioAnalyzer import CHORDS, SEMITONES, Chord

        self.assertEqual(len(set(CHORDS)), 25)
        self.assertTrue(all(grade.plain_chord(c) == c for c in CHORDS))

        def heard(shift):
            bands = np.full(SEMITONES, 0.5)
            for note in (0, 12, 16, 19, 24, 28, 31, 36):          # E major, in the bass and above
                bands[note + shift] = 60.0
            chord = Chord(0.0)
            for _ in range(300):
                chord.hear(bands)
            return CHORDS[chord.now]

        self.assertEqual([heard(k) for k in (0, 1, 5)], ["E", "F", "A"])


if __name__ == "__main__":
    unittest.main()
