"""
research/experiments/models/NewPartAudioAnalyzer.py - Candidate of the music lab: does the song move to a new part?

Run research/scoreboard/runs/2026-12-29_new_part (work list M54). `section_change` was approved by the owner and promoted on
2026-12-30 into music/SectionChangeSignal.py. The class is kept, empty, so past runs still open; the code as graded is
candidate_as_graded.py in the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class NewPartAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `section_change` itself since 2026-12-30."""
