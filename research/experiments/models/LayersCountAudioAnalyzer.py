"""
research/experiments/models/LayersCountAudioAnalyzer.py - Candidate of the music lab: how many of the four families are playing?

Run research/scoreboard/runs/2026-12-28_layers_count (work list M44). `layers` and `other_present` were approved by the owner and
promoted on 2026-12-28 into music/LayersSignal.py. The class is kept, empty, so past runs still open; the code as graded is
candidate_as_graded.py in the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class LayersCountAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `layers` and `other_present` itself since 2026-12-28."""
