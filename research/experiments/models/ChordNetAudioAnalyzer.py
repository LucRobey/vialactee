"""
research/experiments/models/ChordNetAudioAnalyzer.py - Candidate of the music lab: which chord is playing?

Runs research/scoreboard/runs/2026-12-27_chord_net and 2026-12-28_chord_regraded (work list M43). `chord` was approved by the owner
and promoted on 2026-12-28 into music/ChordSignal.py. The class is kept, empty, so past runs still open; the code as graded is
candidate_as_graded.py in each run folder.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class ChordNetAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, which fills `chord` itself since 2026-12-28."""
