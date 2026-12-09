"""Candidate of run 2026-12-09_beat_misses (work list M29), promoted on 2026-12-09 with the owner's approval: on slow
songs heard at double speed, the half of the beats played is chosen on the hats and the kick together.

The rule now lives in music/BeatPlanner.py (`_played_half`); this class is kept empty so the run still opens. The code
as graded is research/scoreboard/runs/2026-12-09_beat_misses/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class HatKickHalfAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The production model, which since 2026-12-09 holds this run's rule."""
