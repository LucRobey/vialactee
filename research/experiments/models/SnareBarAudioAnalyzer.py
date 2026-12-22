"""
research/experiments/models/SnareBarAudioAnalyzer.py - Candidate of the music lab: a bright kick is not a snare.

Run research/scoreboard/runs/2026-12-22_bar_snare_without_low (work list M31). Approved by the owner and promoted on
2026-12-22 into music/BarPositionSignal.py (`LOW_OFF`, `SNARE_LIMIT`). The class is kept, empty, so past runs still open; the code as
graded is runs/2026-12-22_bar_snare_without_low/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class SnareBarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose bar count leaves the kick out of the snare itself since 2026-12-22."""
