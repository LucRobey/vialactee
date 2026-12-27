"""
research/experiments/models/HatNetAudioAnalyzer.py - Candidate of the music lab: when is a hi-hat hit?

Run research/scoreboard/runs/2026-12-27_hat_net (work list M41). `hat` was approved by the
owner and promoted on 2026-12-27 into music/HatSignal.py. The class
is kept, empty, so past runs still open; the code as graded is candidate_as_graded.py in the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class HatNetAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `hat` itself since 2026-12-27."""
