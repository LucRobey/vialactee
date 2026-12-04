"""
research/experiments/models/OctaveJudgeAudioAnalyzer.py - Candidate of the music lab: half of a fast tempo.

PROMOTED on 2026-12-04 with the owner's approval (run research/scoreboard/runs/2026-12-04_octave_backbeat, work
list M08). Its rule now lives in music/TempoOctaveJudge.py, called by the main analyzer. This class is therefore the
production model under its lab name, kept so the run's records and tests can still be replayed by name. Do not add
code here; a new idea is a new candidate.

The code as it was graded is kept in research/scoreboard/runs/2026-12-04_octave_backbeat/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class OctaveJudgeAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The production model: the half-tempo rule was promoted into it (music/TempoOctaveJudge.py)."""
