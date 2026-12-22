"""
music/SubLevelSignal.py - The truth-mirrored signal `band_sub`: how strong are the deepest sounds, under 60 Hz?

Promoted from the music lab on 2026-12-22 with the owner's approval
(research/scoreboard/runs/2026-12-22_band_sub_level/PROPOSAL.md). Used by MultiBandOnsetAudioAnalyzer (the main
analyzer) and by every model built on it, which call `update()` once per tick.

    band_sub   0.0 (-60 dB or less) to 1.0 (-10 dB or more), None until the first audio has reached the speakers

How (the same measure as the truth, research/truth/measures.py `sub_db`):
- the lowest band of the front end runs from 20 to about 185 Hz, too wide for this; so music/AudioIngestion.py keeps the
  energy of the four frequencies of its spectrum between 20 and 60 Hz (`sub_mean_square`, 1.0 = full scale);
- in dB, on a FIXED scale (no automatic gain): 0.2 per 10 dB. `band_bass`, `band_mid` and `band_high` are on a scale
  that follows the song, so the four are not to be compared with one another;
- the edge at 60 Hz is soft: a strong note at 65 Hz still reads fairly high, one at 100 Hz reads nothing;
- speaker time: measured when the audio arrives, written when the speakers reach it.

Real-time (AXIOM-02): fixed-size arrays created in __init__, no array created in update().
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

LOW_DB: float = -60.0       # band_sub 0: a deep sound this quiet is not heard under the music
HIGH_DB: float = -10.0      # band_sub 1: a little above the deepest passages of the lab's tracks (about -12 dB)


class SubLevelSignal:
    """Reads the level under 60 Hz at arrival time; writes it to the record at speaker time."""

    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.lookahead_seconds: float = float(lookahead_seconds)
        self.available: bool = hasattr(ingestion, "sub_mean_square")
        self._cap: int = max(16, int(self.lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap, dtype=np.float64)
        self._value: np.ndarray = np.zeros(self._cap, dtype=np.float64)
        self.reset()

    def reset(self) -> None:
        self._time.fill(0.0)
        self._value.fill(0.0)
        self._write = self._read = self._count = 0

    def update(self, now: float, dt: float, signals: Any) -> None:
        """One tick: note the audio that has just arrived, then write what the speakers are playing now."""
        if not self.available:
            return
        w = self._write
        self._time[w], self._value[w] = now, self._level()
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:                                                       # full: forget the oldest
            self._read = (self._read + 1) % self._cap

        due = self.lookahead_seconds - 0.5 * min(max(dt, 0.0), 0.05)    # the entry closest to look-ahead old
        last = -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last >= 0:                                               # otherwise the slot keeps what it says
            signals.band_sub = float(self._value[last])

    def _level(self) -> float:
        mean_square = self.ingestion.sub_mean_square
        if not mean_square > 1e-12:                                 # digital silence, also catches NaN
            return 0.0
        db = 10.0 * math.log10(mean_square)
        return max(0.0, min(1.0, (db - LOW_DB) / (HIGH_DB - LOW_DB)))
