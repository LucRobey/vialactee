"""
research/experiments/models/StrictEarAudioAnalyzer.py - Candidate of the music lab: a second ear, strict about false voices.

Run research/scoreboard/runs/2026-12-29_strict_ear (work list M52). Approved by the owner and promoted on 2026-12-29 into
music/FamilyEar.py and music/VocalLevelSignal.py. The class is kept, empty, so past runs still open; the code as graded is
candidate_as_graded.py in the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class StrictEarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose voice level also asks the strict ear since 2026-12-29."""
