"""
research/experiments/models/ChordBarAudioAnalyzer.py - Candidate of the music lab: `bar_position` with a chord clue.

Run research/scoreboard/runs/2026-12-09_bar_profile (work list M28). Approved by the owner and promoted on 2026-12-09
into music/BarPositionSignal.py (the change of notes). The class is kept, empty, so past runs still open; the code as
graded is runs/2026-12-09_bar_profile/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class ChordBarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose `bar_position` listens to the change of notes itself since 2026-12-09."""
