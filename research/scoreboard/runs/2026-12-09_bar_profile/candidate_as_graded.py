"""
research/experiments/models/ChordBarAudioAnalyzer.py - Candidate of the music lab: `bar_position` with a chord clue.

Run research/scoreboard/runs/2026-12-09_bar_profile (work list M28). Production's bar counter
(music/BarPositionSignal.py), with one more clue that a beat is beat 1 and not beat 3: how much the 12 notes of the
front end's chroma change between the two beats before and the two beats after.
Everything else (beats, count, look-ahead) is production's.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.BarPositionSignal import CLIP, W_CHG, W_HIGH, W_LOW, W_MID, BarPositionSignal, _RunZ
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

W_NOTES: float = 0.2        # weight of the change of notes
NOTE_BEATS: int = 2         # notes compared over this many beats before and after


class ChordBarSignal(BarPositionSignal):
    """BarPositionSignal plus the change of notes."""

    def __init__(self, lookahead_seconds: float) -> None:
        cap = int((float(lookahead_seconds) + 3.0) * 60.0 * 1.5) + 120
        self._ncum = np.zeros((cap, 12), dtype=np.float64)      # running sum of the notes, entry by entry
        self._nrun = np.zeros(12, dtype=np.float64)
        self._nnow = np.zeros(12, dtype=np.float64)
        self._n0 = np.zeros(12, dtype=np.float64)
        self._n1 = np.zeros(12, dtype=np.float64)
        self._nz = _RunZ()
        self.chroma: Any = None                                  # this tick's 12 notes, set before update()
        super().__init__(lookahead_seconds)

    def reset(self) -> None:
        self._nrun.fill(0.0)
        self._nz.clear()
        self._nval = -1.0           # change of notes of the beat measured last, -1 when not known
        self._calls = 0
        super().reset()

    def _store(self, now: float, rises: Any, levels: Any) -> None:
        w = self._n % self._cap
        if self.chroma is not None:
            x = self._nnow
            np.copyto(x, self.chroma)
            x /= math.sqrt(float(np.dot(x, x))) + 1e-9
            self._nrun += x
        self._ncum[w] = self._nrun
        super()._store(now, rises, levels)

    def _features(self, a: int, h: int) -> bool:
        self._calls += 1
        if not super()._features(a, h):
            return False
        n, cap, w = self._n, self._cap, NOTE_BEATS * h
        self._nval = -1.0
        if a - w - 1 >= max(0, n - cap) and a + w - 1 <= n - 1:
            C, x0, x1 = self._ncum, self._n0, self._n1
            np.subtract(C[(a - 1) % cap], C[(a - w - 1) % cap], out=x0)
            np.subtract(C[(a + w - 1) % cap], C[(a - 1) % cap], out=x1)
            x1 -= x0
            x1 /= w
            self._nval = math.sqrt(float(np.dot(x1, x1)))
        return True

    def _evidence(self) -> None:
        z, f, e = self._z, self._feat, self._e
        if self._calls == 1 and self._nval >= 0.0:              # the beat counted, not one looked at ahead
            self._nz.push(self._nval)
        back = W_MID * z[1].z(f[1]) + W_HIGH * z[2].z(f[2])
        chg = W_CHG * z[3].z(f[3])
        if self._nval >= 0.0:
            chg += W_NOTES * self._nz.z(self._nval)
        low = W_LOW * z[0].z(f[0])
        e[0], e[1], e[2], e[3] = -back + chg + low, back, -back - chg, back
        np.clip(e, -CLIP, CLIP, out=e)

    def _beat(self, now: float, ahead_s: float) -> None:
        self._calls = 0
        super()._beat(now, ahead_s)

    def update_from(self, analyzer: Any, now: float, dt: float) -> None:
        self.chroma = analyzer.ingestion.chroma_values
        super().update_from(analyzer, now, dt)


class ChordBarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer whose `bar_position` also listens to the change of notes."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._bar_position = ChordBarSignal(self.lookahead_seconds)
