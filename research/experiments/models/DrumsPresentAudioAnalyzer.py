"""
research/experiments/models/DrumsPresentAudioAnalyzer.py - Candidate of the music lab: are drums playing?

Run research/scoreboard/runs/2026-12-23_drums_present_kick_runs (work list M34). `drums_present` was approved by the
owner and promoted on 2026-12-23 into music/DrumsPresentSignal.py. The class
is kept, empty, so past runs still open; the code as graded is candidate_as_graded.py in the run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class DrumsPresentAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `drums_present` itself since 2026-12-23."""
