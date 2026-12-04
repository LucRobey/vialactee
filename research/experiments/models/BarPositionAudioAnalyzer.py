"""
research/experiments/models/BarPositionAudioAnalyzer.py - Candidate of the music lab: the `bar_position` slot.

Run research/scoreboard/runs/2026-12-04_bar_position (work list M09). Approved by the owner and promoted on
2026-12-04 into music/BarPositionSignal.py, which the main analyzer calls. The class is kept, empty, so past runs
still open; the code as graded is runs/2026-12-04_bar_position/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BarPositionAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which produces `bar_position` itself since 2026-12-04."""
