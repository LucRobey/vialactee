"""
research/experiments/models/SparseFullnessAudioAnalyzer.py - Promoted into production on 2026-12-08 (work list M12,
run 2026-12-08_fullness_sparse_memory, approved by the owner): `music/FullnessSignal.py` now reads its memory of heard
levels every 15 heard ticks. Kept as an empty subclass so past runs still open; the code as graded is
`research/scoreboard/runs/2026-12-08_fullness_sparse_memory/candidate_as_graded.py`.
"""
from __future__ import annotations

from music.FullnessSignal import FullnessSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class SparseFullnessSignal(FullnessSignal):
    """Production's `FullnessSignal` (the sparse memory is now production's)."""


class SparseFullnessAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model (its `fullness` memory is read 4 times a second since 2026-12-08)."""
