"""
research/experiments/models/SnareNetAudioAnalyzer.py - Candidate of the music lab: when is a snare or a clap hit?

Run research/scoreboard/runs/2026-12-25_snare_net (work list M40). `snare` was approved by the
owner and promoted on 2026-12-25 into music/SnareSignal.py. The class
is kept, empty, so past runs still open; the code as graded is candidate_as_graded.py in the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class SnareNetAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `snare` itself since 2026-12-25."""
