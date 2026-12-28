"""
research/experiments/models/VocalLevelNetAudioAnalyzer.py - Candidate of the music lab: how loud is the voice?

Run research/scoreboard/runs/2026-12-28_vocal_level_net (work list M38). `vocal_level` was approved by the owner and promoted on
2026-12-28 into music/VocalLevelSignal.py. The class is kept, empty, so past runs still open; the code as graded is
candidate_as_graded.py in the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class VocalLevelNetAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `vocal_level` itself since 2026-12-28."""
