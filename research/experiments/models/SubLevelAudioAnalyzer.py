"""
research/experiments/models/SubLevelAudioAnalyzer.py - Candidate of the music lab: the level under 60 Hz.

Run research/scoreboard/runs/2026-12-22_band_sub_level (work list M32). Approved by the owner and promoted on
2026-12-22 into music/SubLevelSignal.py and music/AudioIngestion.py (`sub_mean_square`). The class is kept, empty, so
past runs still open; the code as graded is runs/2026-12-22_band_sub_level/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class SubLevelAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `band_sub` itself since 2026-12-22."""
