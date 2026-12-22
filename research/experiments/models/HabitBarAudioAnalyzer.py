"""
research/experiments/models/HabitBarAudioAnalyzer.py - Candidate of the music lab: a memory for the bar count.

Run research/scoreboard/runs/2026-12-22_bar_downbeat_memory (work list M30). Approved by the owner and promoted on
2026-12-22 into music/BarPositionSignal.py (the habit). The class is kept, empty, so past runs still open; the code as
graded is runs/2026-12-22_bar_downbeat_memory/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class HabitBarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose bar count keeps a habit itself since 2026-12-22."""
