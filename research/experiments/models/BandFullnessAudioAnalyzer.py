"""
research/experiments/models/BandFullnessAudioAnalyzer.py - Candidate of the music lab: the `fullness` slot.

PROMOTED on 2026-11-30 with the owner's approval (run research/scoreboard/runs/2026-11-30_fullness_bands, work
list line M04). Its rule now lives in music/FullnessSignal.py and is written by the main analyzer. This class is
therefore the production model under the candidate's name: it is kept so that the run's records and tests can still
be replayed by name. Do not add code here; a new idea is a new candidate.

The code as it was graded is kept in research/scoreboard/runs/2026-11-30_fullness_bands/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BandFullnessAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The main analyzer: the `fullness` slot was promoted into it (music/FullnessSignal.py)."""
