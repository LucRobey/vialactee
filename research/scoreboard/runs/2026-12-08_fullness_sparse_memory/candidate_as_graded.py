"""
research/experiments/models/SparseFullnessAudioAnalyzer.py - Production model, with the memory of heard levels behind
`fullness` read a few times a second instead of on every tick (work list M12, run 2026-12-08_fullness_sparse_memory).

Production (`music/FullnessSignal.py`) does, on every tick in which sound was heard:
    fade the histogram of heard levels (8 octaves x 110 cells of 1 dB), add the new level of each octave,
    sum each row cumulatively, and read the level under which each octave stays 97% of the time (its "usual" level).
The fade, the cumulative sums and the reading are the heavy part. The levels themselves change little from one tick to
the next, and the memory has a half-life of 60 s: reading it every tick is far more often than it can change.

Here:
    every heard tick:      add the new level of each octave to the histogram (8 additions), keep the tick's time
    every LEARN_EVERY:     fade the histogram once by the time gathered since the last fade, then read the usual levels
    the first heard tick:  read at once (so the signal knows something as soon as production does)

Everything else (the octave levels, the 0.5 s smoothing, the comparison at speaker time, the delay line) is
production's code, unchanged. The value is written at speaker time like production's.

Real-time (AXIOM-02): no new array per tick; one extra float and one extra counter.
"""
from __future__ import annotations

import math

import numpy as np

from music.FullnessSignal import BELOW_HIGHEST_DB, CELL_LOW_DB, CELLS, HALF_LIFE_S, PERCENTILE, FullnessSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

LEARN_EVERY: int = 15     # read the memory every 15 heard ticks: 4 times a second at 60 ticks a second


class SparseFullnessSignal(FullnessSignal):
    """`FullnessSignal` whose memory of heard levels is faded and read every LEARN_EVERY heard ticks."""

    learn_every: int = LEARN_EVERY

    def reset(self) -> None:
        super().reset()
        self._pending_dt: float = 0.0
        self._since: int = 0

    def _learn(self, dt: float) -> None:
        hist = self._hist
        for octave in range(len(self._smooth)):
            level = float(self._smooth[octave])
            if math.isfinite(level):
                hist[octave, max(0, min(CELLS - 1, int(level - CELL_LOW_DB)))] += 1.0
        self._pending_dt += min(max(dt, 0.0), 0.1)
        self._since += 1
        if self._known and self._since < self.learn_every:
            return
        hist *= 0.5 ** (self._pending_dt / HALF_LIFE_S)
        self._pending_dt = 0.0
        self._since = 0
        self._read_usual()

    def _read_usual(self) -> None:
        """Production's reading of the usual loud level of each octave (97th percentile, floor under the highest)."""
        np.cumsum(self._hist, axis=1, out=self._cum)
        np.multiply(self._cum[:, -1:], PERCENTILE, out=self._target)
        np.less(self._cum, self._target, out=self._under)
        np.sum(self._under, axis=1, out=self._cell)
        np.add(self._cell, CELL_LOW_DB + 0.5, out=self._usual)
        np.maximum(self._usual, float(self._usual.max()) - BELOW_HIGHEST_DB, out=self._usual)
        self._known = True


class SparseFullnessAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model; `fullness` from the same rule with its memory read 4 times a second."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._fullness = SparseFullnessSignal(self.ingestion, self.lookahead_seconds)
