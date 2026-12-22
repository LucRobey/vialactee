"""
research/experiments/models/BreakdownAudioAnalyzer.py - Candidate of the music lab: the kick has left, the music goes on.

Run research/scoreboard/runs/2026-12-22_breakdown_kick_gap (work list M35). `breakdown` was approved by the owner and
promoted on 2026-12-22 into music/BreakdownSignal.py. The class is kept, empty, so past runs still open; the code as
graded is runs/2026-12-22_breakdown_kick_gap/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BreakdownAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `breakdown` itself since 2026-12-22."""
