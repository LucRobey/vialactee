"""
research/experiments/models/VocalPresentMoreAudioAnalyzer.py - Candidate of the music lab: is someone singing?

Run research/scoreboard/runs/2026-12-23_vocal_present_more_songs (work list M39). `vocal_present` was approved by the
owner and promoted on 2026-12-23 into music/VocalPresentSignal.py, its weights into music/VocalPresentNet.npz. The class
is kept, empty, so past runs still open; the code as graded is candidate_as_graded.py in the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class VocalPresentMoreAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `vocal_present` itself since 2026-12-23."""
