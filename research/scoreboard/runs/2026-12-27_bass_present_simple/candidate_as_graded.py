"""
research/experiments/models/BassPresentAudioAnalyzer.py - Candidate of the music lab: is a bass line playing?

Run research/scoreboard/runs/2026-12-27_bass_present_simple (work list M42). Fills `bass_present`: True, False, None until the
first audio has reached the speakers. With l the level music/BassLevelSignal.py measures (`bass_level`, at arrival time):

    m = mean of l over the last WINDOW_S
    bass_present = yes when m > ON, no when m < OFF, unchanged in between

Nothing of the future is used; while there is a look-ahead the answer is released LAG_S earlier.
A low guitar or keyboard can pass for a bass. Real-time (AXIOM-02): fixed-size arrays created in __init__.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

WINDOW_S: float = 0.5
ON: float = 0.54
OFF: float = 0.42
LAG_S: float = 0.3


class BassPresent:
    def __init__(self, lookahead_seconds: float) -> None:
        self.wait = max(0.0, float(lookahead_seconds) - LAG_S)
        self._cap = int((self.wait + WINDOW_S) * 60 * 1.5) + 16
        self._time, self._level = np.zeros(self._cap), np.zeros(self._cap)
        self._on = np.zeros(self._cap, dtype=bool)
        self.reset()

    def reset(self) -> None:
        for a in (self._time, self._level, self._on):
            a.fill(0)
        self._w = self._tail = self._r = 0
        self._sum, self.on = 0.0, False

    def update(self, now: float, dt: float, level: float, signals: Any) -> None:
        cap, w = self._cap, self._w
        self._tail = max(self._tail, w - cap + 1)
        self._time[w % cap], self._level[w % cap] = now, level
        self._sum += level
        self._w = w + 1
        while self._tail < w and self._time[self._tail % cap] <= now - WINDOW_S:
            self._sum -= float(self._level[self._tail % cap])
            self._tail += 1
        self.on = self._sum / (self._w - self._tail) > (OFF if self.on else ON)
        self._on[w % cap] = self.on
        self._r, last = max(self._r, self._w - cap), -1
        while self._r < self._w and now - self._time[self._r % cap] >= self.wait - 0.5 * min(max(dt, 0.0), 0.05):
            last = self._r % cap
            self._r += 1
        if last >= 0 and signals is not None and signals.loudness is not None:
            signals.bass_present = bool(self._on[last])


class BassPresentAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus `bass_present`."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._bass_present = BassPresent(self.lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_bass_present"):                   # the parent may call it while it is being built
            self._bass_present.reset()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        b = self._bass_level
        self._bass_present.update(current_time, dt, float(b._value[b._write - 1]), self.signals)
