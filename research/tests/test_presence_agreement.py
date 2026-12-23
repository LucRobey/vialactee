"""vocal_present is graded only where two separation models give the same answer (scoreboard.AGREED_PRESENCE)."""
import numpy as np

from research.scoreboard import scoreboard
from research.truth import measures

N = 60 * 20
MIX = np.full(N, -10.0)
SIG = {"truth": "regions.vocal_present"}


def _curves(second_until):
    """The first model hears a voice from 0 to 20 s, the second one until `second_until`."""
    a, b = np.full(N, -60.0), np.full(N, -60.0)
    a[: 20 * 20], b[: int(second_until * 20)] = -14.0, -14.0
    return {"loud_db": MIX, "stem_vocals_db": a, "stem_vocals_db_2": b}


def _grade(est_until, curves):
    est = np.zeros(60 * 60)
    est[: int(est_until * 60)] = 1.0
    truth = {"beats": [], "regions": {"vocal_present": [{"start": 0.0, "end": 20.0, "level": "M1"}]}}
    return scoreboard.grade_signal(SIG, est, truth, curves, 60.0)


def test_the_moments_of_disagreement_do_not_count():
    curves = _curves(40.0)
    same = measures.presence_agreement(curves["stem_vocals_db"], curves["stem_vocals_db_2"], MIX, 15.0)
    assert same[10 * 20] == 1 and same[30 * 20] == 0 and same[50 * 20] == 1
    assert _grade(20.0, curves)["checked"] > 0.95 and _grade(39.0, curves)["checked"] > 0.95


def test_a_false_voice_where_both_say_nobody_sings_costs():
    assert _grade(50.0, _curves(20.0))["checked"] < 0.70


def test_a_song_with_only_one_answer_is_not_graded():
    assert np.isnan(_grade(20.0, _curves(60.0))["checked"])


def test_a_lane_checked_by_ear_counts_everywhere():
    curves, est = _curves(40.0), np.zeros(60 * 60)
    est[: 39 * 60] = 1.0
    truth = {"beats": [], "owner": {"layers": {"vocal_present": {"reviewed": True}}},
             "regions": {"vocal_present": [{"start": 0.0, "end": 20.0, "level": "A"}]}}
    assert scoreboard.grade_signal(SIG, est, truth, curves, 60.0)["checked"] < 0.80       # wrongly on from 20 to 39 s


def test_drums_count_only_where_the_kick_lane_agrees_too():
    """Both tools say no drums from 20 s on, but a kick is heard until 40 s: that part is not graded."""
    quiet, loud = np.full(N, -60.0), np.full(N, -60.0)
    quiet[: 20 * 20], loud[: 20 * 20] = -14.0, -14.0
    curves = {"loud_db": MIX, "stem_drums_db": quiet, "stem_drums_db_2": loud}
    truth = {"beats": [], "regions": {"drums_present": [{"start": 0.0, "end": 20.0, "level": "M1"}],
                                      "kick_present": [{"start": 0.0, "end": 40.0, "level": "M2"}]}}
    est = np.zeros(60 * 60)
    est[: 39 * 60] = 1.0
    assert scoreboard.grade_signal({"truth": "regions.drums_present"}, est, truth, curves, 60.0)["checked"] > 0.95
    est[: 55 * 60] = 1.0
    assert scoreboard.grade_signal({"truth": "regions.drums_present"}, est, truth, curves, 60.0)["checked"] < 0.70
