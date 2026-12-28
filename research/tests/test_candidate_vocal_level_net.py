"""How the scoreboard grades `vocal_level` (a song with almost no singing is not graded), and the lab class of the run 2026-12-28_vocal_level_net, promoted
on 2026-12-28: it must stay an empty subclass of the main analyzer. The signal itself is tested in tests/test_vocal_level_signal.py."""
import unittest

import numpy as np

from research.scoreboard.scoreboard import SPEC, grade_signal


class TestPromotedCandidate(unittest.TestCase):
    def test_it_adds_nothing_to_the_main_analyzer(self):
        from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
        from research.experiments.models.VocalLevelNetAudioAnalyzer import VocalLevelNetAudioAnalyzer

        self.assertTrue(issubclass(VocalLevelNetAudioAnalyzer, MultiBandOnsetAudioAnalyzer))
        self.assertEqual([n for n in vars(VocalLevelNetAudioAnalyzer) if not n.startswith("_")], [])


class TestVocalLevelGrading(unittest.TestCase):
    def test_a_song_with_almost_no_singing_is_not_graded(self):
        sig = next(s for s in SPEC["signals"] if s["name"] == "vocal_level")
        curve = np.sin(np.arange(2000) / 30.0) * 20 - 30
        curves = {"loud_db": np.zeros(2000), "stem_vocals_db": curve, "vocals_agree": np.ones(2000)}
        for seconds, graded in ((50.0, True), (10.0, False)):
            truth = {"beats": [], "regions": {"vocal_present": [{"start": 0.0, "end": seconds, "level": "M1"}]}}
            self.assertEqual(np.isfinite(grade_signal(sig, np.repeat(curve, 3), truth, curves, 60.0)["checked"]), graded)


if __name__ == "__main__":
    unittest.main()
