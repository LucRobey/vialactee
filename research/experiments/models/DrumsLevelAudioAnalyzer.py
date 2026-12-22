"""
research/experiments/models/DrumsLevelAudioAnalyzer.py - Candidate of the music lab: how loud the drums are.

Run research/scoreboard/runs/2026-12-22_drums_level_rises (work list M33). `drums_level` was approved by the owner and
promoted on 2026-12-22 into music/DrumsLevelSignal.py; `drums_present`, tried in the same run, was not proposed. The class
is kept, empty, so past runs still open; the code as graded is runs/2026-12-22_drums_level_rises/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class DrumsLevelAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `drums_level` itself since 2026-12-22."""
