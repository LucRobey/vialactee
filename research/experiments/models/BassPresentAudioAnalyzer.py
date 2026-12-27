"""
research/experiments/models/BassPresentAudioAnalyzer.py - Candidate of the music lab: is a bass line playing?

Runs research/scoreboard/runs/2026-12-27_bass_present_level (dropped) and 2026-12-27_bass_present_simple (work list M42). `bass_present`
was approved by the owner and promoted on 2026-12-27 into music/BassPresentSignal.py. The class is kept, empty, so past runs still
open; the code as graded is candidate_as_graded.py in each run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BassPresentAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `bass_present` itself since 2026-12-27."""
