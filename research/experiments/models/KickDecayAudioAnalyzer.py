"""
research/experiments/models/KickDecayAudioAnalyzer.py - Candidate of the music lab: a kick must die away.

PROMOTED on 2026-12-01 with the owner's approval (run research/scoreboard/runs/2026-12-01_kick_false_alarms, work
list M10). The decay test now lives in music/BandKickSignals.py (`_measure`), used by the main analyzer. This class is
therefore the production model under its lab name, kept so the run's records and tests can still be replayed by name.
Do not add code here; a new idea is a new candidate.

The code as it was graded is kept in research/scoreboard/runs/2026-12-01_kick_false_alarms/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class KickDecayAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The production model: the decay test was promoted into it (music/BandKickSignals.py)."""
