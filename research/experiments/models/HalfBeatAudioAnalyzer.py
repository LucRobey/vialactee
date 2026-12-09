"""Candidate of run 2026-12-09_slow_beats (work list M20), promoted on 2026-12-09 with the owner's approval: on slow
songs heard at double speed, the beat planner plays every other beat, the half with the hats and snares.

The rule now lives in music/BeatPlanner.py (`_played_half`); this class is kept empty so the run still opens. The code
as graded is research/scoreboard/runs/2026-12-09_slow_beats/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class HalfBeatAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The production model, which since 2026-12-09 holds this run's rule."""
