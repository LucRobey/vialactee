"""
research/experiments/models/BarCount8AudioAnalyzer.py - Candidate of the music lab: `bar_position` on doubled beats.

Run research/scoreboard/runs/2026-12-04_bar_on_planned_beats (work list M19). Production model with one thing changed:
the `bar_position` counter (music/BarPositionSignal.py) also keeps a second count that spans 8 of our beats per bar,
each position held over two beats, fed with the same evidence on every other beat. The slot shows that count while the
tempo the analyzer reports (`effective_bpm`, halved by the tempo judge) is between 0.4 and 0.6 of the rate of the beats
played: then our beats run at double speed, and four of them are only half a bar. Otherwise production's count.

Settings chosen on the ten open tracks by research/scoreboard/runs/2026-12-04_bar_on_planned_beats/tune_bar8.py.
Real-time (AXIOM-02): every array is created in __init__ and updated in place.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional

import numpy as np

from music import BarPositionSignal as bps
from music.BarPositionSignal import BarPositionSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.RhythmConfig import RhythmConfig

HALF_LO, HALF_HI = 0.4, 0.6     # reported tempo / beat rate in this band: our beats run at double speed


class _BarPosition48(BarPositionSignal):
    """Production's four-beat count, plus an eight-beat count shown while the beats run at double speed."""

    def __init__(self, lookahead_seconds: float) -> None:
        self._S8 = np.zeros(8, dtype=np.float64)
        self._tmp8 = np.zeros(8, dtype=np.float64)
        self._e8 = np.zeros(8, dtype=np.float64)
        self._look8 = np.zeros(8, dtype=np.float64)
        self.half = False
        super().__init__(lookahead_seconds)

    def _new_count(self) -> None:
        super()._new_count()
        self._S8.fill(0.0)

    def _fill_e8(self) -> None:
        """Evidence of the current features on the 8 states: positions on even states, nothing on the odd ones."""
        self._e8.fill(0.0)
        for p in range(4):
            self._e8[2 * p] = self._e[p]

    def _beat(self, now: float, ahead_s: float) -> None:
        """Production's count (unchanged), then the eight-beat count on the same beat."""
        S8 = self._S8
        first = self._last is None or (now + ahead_s) - self._last > bps.RESET_S
        super()._beat(now, ahead_s)                # updates self._S, the gaps, the features and self._pos
        if first:
            S8.fill(0.0)                           # super() started a new count (cleared S8 too)
        m = min(self._ngaps, bps.N_GAPS)
        if m > 0:
            srt = self._sorted[:m]
            np.copyto(srt, self._gaps[:m])
            srt.sort()
            ibi = 0.5 * (srt[(m - 1) // 2] + srt[m // 2])
        else:
            ibi = 30.0
        ibi = min(60.0, max(12.0, ibi))
        h = int(ibi)
        if not first and m > 0:
            gap = self._gaps[(self._ngaps - 1) % bps.N_GAPS]
            r = gap / ibi
            step = 0 if r < bps.INSERT_R else (2 if r > bps.SKIP_R else 1)
            total = float(np.logaddexp.reduce(S8))
            tmp = self._tmp8
            for p in range(8):
                tmp[p] = S8[(p - step) % 8]
            np.add(tmp, math.log(1.0 - bps.EPS), out=tmp)
            np.logaddexp(tmp, math.log(bps.EPS / 7.0) + total, out=S8)
            S8 -= S8.max()
        a = self._speaker_entry(now) + int(round(ahead_s * bps.FPS))
        if self._features(a, h):                    # z statistics already pushed by super(): evidence only
            self._evidence()
            self._fill_e8()
            S8 += self._e8
            np.maximum(S8, S8.max() - bps.CAP_S, out=S8)
        if not self.half:
            return
        look = self._look8
        look.fill(0.0)
        K = int((self.lookahead_seconds * bps.FPS - 2 * ibi) // ibi)
        for k in range(1, K + 1):
            if not self._features(int(round(a + k * ibi)), h):
                break
            self._evidence()
            self._fill_e8()
            for p in range(8):
                look[p] += bps.W_AHEAD * self._e8[(p + k) % 8]
        np.add(S8, look, out=look)
        self._pos = int(np.argmax(look)) // 2 + 1

    def update_from(self, analyzer: Any, now: float, dt: float) -> None:
        beats = getattr(analyzer, "_beats", None)
        phase, bpm = beats.phase_and_bpm(analyzer) if beats is not None else (analyzer.speaker_phase, analyzer.bpm)
        ratio = float(analyzer.effective_bpm) / max(1.0, float(bpm))
        self.half = HALF_LO < ratio < HALF_HI
        self.update(now, dt, analyzer.dE, analyzer.ingestion.multiband_fft_values, analyzer.is_beat,
                    phase, bpm, analyzer.signals)


class BarCount8AudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model; `bar_position` counts 8 beats per bar while the beats run at double speed."""

    def __init__(self, ingestion: Any = None, infos: Optional[Dict[str, Any]] = None,
                 config: Optional[RhythmConfig] = None) -> None:
        super().__init__(ingestion=ingestion, infos=infos, config=config)
        self._bar_position = _BarPosition48(self.lookahead_seconds)
