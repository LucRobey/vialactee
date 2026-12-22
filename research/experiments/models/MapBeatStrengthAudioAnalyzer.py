"""
research/experiments/models/MapBeatStrengthAudioAnalyzer.py - Candidate of the music lab: `beat_strength`, narrower scale.

Run research/scoreboard/runs/2026-12-22_beat_strength_map (work list M22). Approved by the owner and promoted on
2026-12-22 into music/BeatStrengthSignal.py (FLOOR_DB). The class is kept, empty, so past runs still open; the code as
graded is runs/2026-12-22_beat_strength_map/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class MapBeatStrengthAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose `beat_strength` reads 0 from 12 dB under the loud hits itself since 2026-12-22."""
