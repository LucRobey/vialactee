"""AttackNoBeatAudioAnalyzer - promoted into production on 2026-12-08 (run 2026-12-08_no_beat_pulse, M11).

The attack share is now music/LowAttackShare.py, read by music/BandKickSignals.py as a second reason for "no beat".
This name stays so past runs still open; the code as graded is
research/scoreboard/runs/2026-12-08_no_beat_pulse/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class AttackNoBeatAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The production model (the candidate's rule is now in it)."""
