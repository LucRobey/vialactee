"""
research/experiments/models/FamilyEarAudioAnalyzer.py - Candidate of the music lab: one ear for the four families.

Run research/scoreboard/runs/2026-12-29_family_ear (work list M50). Approved by the owner and promoted on 2026-12-29 into
music/FamilyEar.py, music/VocalLevelSignal.py and music/BassPresentSignal.py. The class is kept, empty, so past runs still open; the
code as graded is candidate_as_graded.py in the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class FamilyEarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose voice level and bass answer read the shared ear since 2026-12-29."""
