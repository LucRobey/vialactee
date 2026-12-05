"""
research/experiments/models/BarCount8AudioAnalyzer.py - Candidate of the music lab: `bar_position` on doubled beats.

Run research/scoreboard/runs/2026-12-04_bar_on_planned_beats (work list M19). Approved by the owner and promoted on
2026-12-05 into music/BarPositionSignal.py (the eight-beat count). The class is kept, empty, so past runs still open;
the code as graded is runs/2026-12-04_bar_on_planned_beats/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BarCount8AudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose `bar_position` counts eight beats per bar on doubled beats since 2026-12-05."""
