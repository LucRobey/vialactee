"""
research/experiments/models/KickLevelAudioAnalyzer.py - Candidate of the music lab: the `kick_level` slot.

PROMOTED on 2026-12-02 with the owner's approval (run research/scoreboard/runs/2026-12-02_kick_level_envelope, work
list M06). Its rule now lives in music/KickLevelSignal.py, called by the main analyzer. This class is therefore the
production model under its lab name, kept so the run's records and tests can still be replayed by name. Do not add
code here; a new idea is a new candidate.

The code as it was graded is kept in research/scoreboard/runs/2026-12-02_kick_level_envelope/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class KickLevelAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The production model: `kick_level` was promoted into it (music/KickLevelSignal.py)."""
