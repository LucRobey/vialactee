"""
research/experiments/models/LayersCountAudioAnalyzer.py - Candidate of the music lab: how many of the four families are playing?

Run research/scoreboard/runs/2026-12-28_layers_count (work list M44). Fills two slots, None until the first audio has reached the speakers:

    m = mean of other_level (as heard at arrival) over the last WINDOW_S
    other_present = yes when m > ON, no when m < OFF, unchanged in between
    layers        = drums_present + bass_present + vocal_present + other_present          0 to 4

`other_present` is late by about LAG_S; while there is a look-ahead it is released that much earlier.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

WINDOW_S = 1.0
ON = 0.45
OFF = 0.37
LAG_S = 0.5


class Layers:
    def __init__(self, lookahead_seconds: float) -> None:
        self.wait = max(0.0, float(lookahead_seconds) - LAG_S)
        self._cap = int((self.wait + WINDOW_S) * 60 * 1.5) + 16
        self._time, self._level, self._on = np.zeros(self._cap), np.zeros(self._cap), np.zeros(self._cap, dtype=bool)
        self.reset()

    def reset(self) -> None:
        self._w = self._tail = self._r = 0                           # written, left the mean, released
        self._sum = 0.0
        self.on = False

    def update(self, now: float, dt: float, level: float, signals: Any) -> None:
        cap, w = self._cap, self._w
        while self._tail < w and (self._time[self._tail % cap] <= now - WINDOW_S or self._tail <= w - cap):
            self._sum -= float(self._level[self._tail % cap])
            self._tail += 1
        self._time[w % cap], self._level[w % cap] = now, level
        self._sum += level
        self._w = w + 1
        self.on = self._sum / (self._w - self._tail) > (OFF if self.on else ON)
        self._on[w % cap] = self.on
        self._r, last = max(self._r, self._w - cap), -1
        while self._r < self._w and now - self._time[self._r % cap] >= self.wait - 0.5 * min(max(dt, 0.0), 0.05):
            last = self._r % cap
            self._r += 1
        if last >= 0 and signals is not None and signals.loudness is not None:
            signals.other_present = bool(self._on[last])
            four = (signals.drums_present, signals.bass_present, signals.vocal_present, signals.other_present)
            if None not in four:
                signals.layers = sum(four)


class LayersCountAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus `other_present` and `layers`."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._layers = Layers(self.lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_layers"):                         # the parent may call it while it is being built
            self._layers.reset()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        other = self._other_level                            # its newest value, before it waits for the speakers
        self._layers.update(current_time, dt, float(other._value[(other._write - 1) % other._cap]), self.signals)
