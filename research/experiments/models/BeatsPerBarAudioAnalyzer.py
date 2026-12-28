"""
research/experiments/models/BeatsPerBarAudioAnalyzer.py - Candidate of the music lab: are there three or four beats in a bar?

Run research/scoreboard/runs/2026-12-28_beats_per_bar_three (work list M46). `beats_per_bar` was approved by the owner and promoted on
2026-12-28 into music/BeatsPerBarSignal.py. The class is kept, empty, so past runs still open; the code as graded is candidate_as_graded.py in
the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BeatsPerBarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `beats_per_bar` itself since 2026-12-28."""
