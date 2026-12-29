"""
research/experiments/models/BarLiveAudioAnalyzer.py - Candidate of the music lab: `bar_position` without the look-ahead.

Run research/scoreboard/runs/2026-12-29_bar_position_live (work list M49). Approved by the owner and promoted on 2026-12-29 into
music/BarPositionSignal.py. The class is kept, empty, so past runs still open; the code as graded is candidate_as_graded.py in
the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BarLiveAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose bar count also works with live sound since 2026-12-29."""
