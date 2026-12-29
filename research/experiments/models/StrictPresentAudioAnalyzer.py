"""
research/experiments/models/StrictPresentAudioAnalyzer.py - Candidate of the music lab: the strict ear also votes on "is someone singing?".

Run research/scoreboard/runs/2026-12-29_strict_present (work list M53). Approved by the owner and promoted on 2026-12-29 into
music/VocalPresentSignal.py. The class is kept, empty, so past runs still open; the code as graded is candidate_as_graded.py in the run
folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class StrictPresentAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose `vocal_present` also asks the ears since 2026-12-29."""
