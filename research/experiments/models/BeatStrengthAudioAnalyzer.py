"""
research/experiments/models/BeatStrengthAudioAnalyzer.py - Candidate of the music lab: the `beat_strength` slot.

Run research/scoreboard/runs/2026-12-04_beat_strength (work list M07). Approved by the owner and promoted on
2026-12-04 into music/BeatStrengthSignal.py, which the main analyzer calls. The class is kept, empty, so past runs
still open; the code as graded is runs/2026-12-04_beat_strength/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BeatStrengthAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which produces `beat_strength` itself since 2026-12-04."""
