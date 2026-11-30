"""
research/experiments/models/BandFullnessAudioAnalyzer.py - Candidate of the music lab: the `fullness` slot.

Run research/scoreboard/runs/2026-11-30_fullness_bands, work list line M04. The main analyzer, unchanged, plus

    fullness   0.0 (nothing, or silence) to 1.0 (all eight octaves busy), None until the first audio has reached
               the speakers

How (the truth's recipe, research/truth/measures.py `fullness`, with a "usual loud level" that can be known live):
- on every tick the power of the 32 bands is shared out over 8 octaves (40 Hz to 16 kHz) and put in dB;
- each octave's level is averaged over 0.5 s, centred;
- the usual loud level of an octave is the level it stays under 97% of the time, over what has been HEARD, the 5 s
  not yet played included; old music fades from it (half in 60 s of sound). The truth takes the whole song;
- no octave's usual level is taken lower than 6 dB under the highest of the eight: a part of the spectrum that the
  music has not used yet does not pass for full because a faint sound is its loudest so far;
- an octave counts as busy from 18 dB under its usual level: nothing at 24 dB under, fully from 12 dB under, in
  between in proportion (the truth switches at 15 dB under; a ramp follows it better);
- silence reads 0.0. A change of input volume moves the levels and the usual levels together (once the fading memory
  has caught up);
- speaker time: measured when the audio arrives, written when the speakers reach it.

Real-time (AXIOM-02): fixed-size arrays created in __init__, filled in place on every tick.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

OCTAVE_EDGES_HZ = (40, 80, 160, 320, 640, 1280, 2560, 5120, 16000)   # those of the truth
SMOOTH_TICKS: int = 30           # 0.5 s at 60 ticks a second
AHEAD_TICKS: int = 14            # ticks of the window that come after the instant it describes
PERCENTILE: float = 0.97         # the usual loud level of an octave: under it this share of the time
HALF_LIFE_S: float = 60.0        # sound heard this long ago counts half
BELOW_HIGHEST_DB: float = 6.0    # no usual level lower than this far under the highest of the eight
ACTIVE_DB: float = 18.0          # an octave this far under its usual level counts half
RAMP_DB: float = 12.0            # width of the passage from not busy to busy
FLOOR_DB: float = -75.0          # an octave under this level is never busy
SILENT_DB: float = -53.0         # whole mix, as read from the bands, under this: silence
CELL_LOW_DB: float = -100.0      # the histogram of heard levels: 1 dB cells from here
CELLS: int = 110


class BandFullness:
    """Measures how filled the spectrum is at arrival time; writes it to the record at speaker time."""

    def __init__(self, ingestion: Any, lookahead_seconds: float) -> None:
        self.ingestion = ingestion
        self.lookahead_seconds: float = float(lookahead_seconds)
        matrix = getattr(ingestion, 'multiband_weight_matrix', None)
        self.available: bool = matrix is not None
        if matrix is None:
            return

        n_bands = matrix.shape[0]
        octaves = len(OCTAVE_EDGES_HZ) - 1
        freqs = np.fft.rfftfreq(ingestion.buffer_size, 1.0 / ingestion.sample_rate)
        # share of each band's weight that falls in each octave (octaves x bands)
        self._share: np.ndarray = np.stack([matrix[:, (freqs >= lo) & (freqs < hi)].sum(axis=1)
                                            for lo, hi in zip(OCTAVE_EDGES_HZ[:-1], OCTAVE_EDGES_HZ[1:])])
        # band value squared to mean square of the signal: bins covered by the band, and the front end's scaling
        scale = 150.0 / (ingestion.buffer_size / 1024.0)
        window = float(np.sum(ingestion.hanning_window ** 2))
        self._to_power: np.ndarray = (2.0 / (ingestion.buffer_size * window * scale ** 2)
                                      / np.maximum(matrix.max(axis=1), 1e-12))

        self._power: np.ndarray = np.zeros(n_bands, dtype=np.float64)
        self._now_db: np.ndarray = np.zeros(octaves, dtype=np.float64)
        self._recent: np.ndarray = np.zeros((SMOOTH_TICKS, octaves), dtype=np.float64)
        self._recent_time: np.ndarray = np.zeros(SMOOTH_TICKS, dtype=np.float64)
        self._recent_heard: np.ndarray = np.zeros(SMOOTH_TICKS, dtype=bool)
        self._smooth: np.ndarray = np.zeros(octaves, dtype=np.float64)

        self._hist: np.ndarray = np.zeros((octaves, CELLS), dtype=np.float64)
        self._cum: np.ndarray = np.zeros((octaves, CELLS), dtype=np.float64)
        self._under: np.ndarray = np.zeros((octaves, CELLS), dtype=bool)
        self._target: np.ndarray = np.zeros((octaves, 1), dtype=np.float64)
        self._cell: np.ndarray = np.zeros(octaves, dtype=np.int64)
        self._usual: np.ndarray = np.zeros(octaves, dtype=np.float64)
        self._busy: np.ndarray = np.zeros(octaves, dtype=np.float64)

        self._cap: int = max(16, int(self.lookahead_seconds * 60 * 1.5) + 2)
        self._time: np.ndarray = np.zeros(self._cap, dtype=np.float64)
        self._level: np.ndarray = np.zeros((self._cap, octaves), dtype=np.float64)
        self._heard: np.ndarray = np.zeros(self._cap, dtype=bool)
        self.reset()

    def reset(self) -> None:
        if not self.available:
            return
        for a in (self._recent, self._recent_time, self._hist, self._usual, self._time, self._level):
            a.fill(0.0)
        self._recent_heard.fill(False)
        self._heard.fill(False)
        self._ticks = 0
        self._known = False                      # has any sound been heard to compare with?
        self._write = self._read = self._count = 0

    def update(self, now: float, dt: float, signals: Any) -> None:
        """One tick: measure the audio that has just arrived, then write what the speakers are playing now."""
        if not self.available:
            return
        self._arrive(now, dt)
        self._write_slot(now, dt, signals)

    def _arrive(self, now: float, dt: float) -> None:
        power = self._power
        np.square(self.ingestion.multiband_fft_values, out=power)
        power *= self._to_power
        total = float(power.sum())
        np.dot(self._share, power, out=self._now_db)
        self._now_db += 1e-12
        np.log10(self._now_db, out=self._now_db)
        self._now_db *= 10.0

        i = self._ticks % SMOOTH_TICKS
        self._recent[i] = self._now_db
        self._recent_time[i] = now
        self._recent_heard[i] = total > 10.0 ** (SILENT_DB / 10.0)       # False for NaN too
        self._ticks += 1
        if self._ticks <= AHEAD_TICKS:
            return
        filled = min(self._ticks, SMOOTH_TICKS)
        np.sum(self._recent[:filled], axis=0, out=self._smooth)
        self._smooth /= filled
        centre = (self._ticks - 1 - AHEAD_TICKS) % SMOOTH_TICKS
        heard = bool(self._recent_heard[centre])
        if heard:
            self._learn(dt)
        self._push(float(self._recent_time[centre]), heard)

    def _learn(self, dt: float) -> None:
        """Add the smoothed levels to what has been heard and read the usual loud level of each octave."""
        hist = self._hist
        hist *= 0.5 ** (min(max(dt, 0.0), 0.1) / HALF_LIFE_S)
        for octave in range(len(self._smooth)):
            level = float(self._smooth[octave])
            if math.isfinite(level):
                hist[octave, max(0, min(CELLS - 1, int(level - CELL_LOW_DB)))] += 1.0
        np.cumsum(hist, axis=1, out=self._cum)
        np.multiply(self._cum[:, -1:], PERCENTILE, out=self._target)
        np.less(self._cum, self._target, out=self._under)
        np.sum(self._under, axis=1, out=self._cell)
        np.add(self._cell, CELL_LOW_DB + 0.5, out=self._usual)
        np.maximum(self._usual, float(self._usual.max()) - BELOW_HIGHEST_DB, out=self._usual)
        self._known = True

    def _push(self, when: float, heard: bool) -> None:
        w = self._write
        self._time[w] = when
        self._level[w] = self._smooth
        self._heard[w] = heard
        self._write = (w + 1) % self._cap
        if self._count < self._cap:
            self._count += 1
        else:                                                       # full: forget the oldest
            self._read = (self._read + 1) % self._cap

    def _write_slot(self, now: float, dt: float, signals: Any) -> None:
        """Compare what the speakers are playing now with the usual levels known now (5 s further on)."""
        due = self.lookahead_seconds - 0.5 * min(max(dt, 0.0), 0.05)
        last = -1
        while self._count > 0 and now - self._time[self._read] >= due:
            last = self._read
            self._read = (last + 1) % self._cap
            self._count -= 1
        if last < 0:                                                # the slot keeps what it says
            return
        if not (self._heard[last] and self._known):
            signals.fullness = 0.0
            return
        busy = self._busy
        np.subtract(self._level[last], self._usual, out=busy)
        busy += ACTIVE_DB
        busy /= RAMP_DB
        busy += 0.5
        np.clip(busy, 0.0, 1.0, out=busy)
        for octave in range(len(busy)):
            if not self._level[last, octave] >= FLOOR_DB:
                busy[octave] = 0.0
        signals.fullness = float(busy.sum()) / len(busy)


class BandFullnessAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The main analyzer plus the `fullness` slot."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._fullness = BandFullness(self.ingestion, self.lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, '_fullness'):                # the base class may reset while it is being built
            self._fullness.reset()

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._fullness.update(current_time, dt, self.signals)
