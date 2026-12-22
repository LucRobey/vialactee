"""
research/experiments/models/BassLevelAudioAnalyzer.py - Candidate of the music lab: the level of the bass line.

Run research/scoreboard/runs/2026-12-22_bass_level_low_bands (work list M36). `bass_level` was approved by the owner and
promoted on 2026-12-22 into music/BassLevelSignal.py. The class is kept, empty, so past runs still open; the code as
graded is runs/2026-12-22_bass_level_low_bands/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BassLevelAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `bass_level` itself since 2026-12-22."""
