"""Candidate for work list M08 (run 2026-12-04_octave_backbeat): halve a fast tempo when half of it fits as well.

Production's tempo judge picks among T/2, T and 2T the one whose pulse train best matches the onsets of the 5 s
look-ahead, times a soft preference for tempos near 125 BPM. On slow songs played with eighth notes it picks the
double. This candidate keeps production's tempo follower untouched (`self.bpm`, the beat phase, the flywheel) and
only decides, at each sweep, whether to report half of it:

    half  <=>  B >= MIN_BPM  and  p(B/2) > RATIO * p(B)

where B is production's tempo and p(x) the judge's own match score (best correlation over phases) for tempo x on
the same window. When half, `effective_bpm` (what the Listener copies into `bpm`) is B/2 and every other beat of
production's flywheel is dropped: the one kept is the parity whose beats carry more onset energy at speaker time.
"""
from __future__ import annotations

import numpy as np

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class OctaveJudgeAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model; reports half its tempo (and every other beat) when the half tempo fits nearly as well."""

    MIN_BPM: float = 140.0       # only a fast tempo may be halved
    RATIO: float = 0.55          # half tempo fits "nearly as well": its match score above 55% of the chosen tempo's
    PARITY_KEEP: float = 0.8     # memory of the beat energy of each parity, per beat (about 5 beats)
    DROP_BEATS: bool = False     # grades 1-2 dropped every other beat while halved (gate failed on `beat`); grade 3 keeps them

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._half: bool = False
        self._parity: int = 0
        self._parity_energy = np.zeros(2, dtype=np.float64)

    def reset(self) -> None:
        super().reset()
        self._half = False
        self._parity = 0
        self._parity_energy.fill(0.0)

    @property
    def effective_bpm(self) -> float:
        return float(self.bpm * 0.5 if self._half else self.bpm)

    def _match(self, bpm: float, buf_std: float) -> float:
        b = int(round(bpm))
        if b not in self.templates:
            return 0.0
        p_buf = self.p_scores_buffers[b]
        np.dot(self.templates[b], self.y_centered, out=p_buf)
        return float(np.max(p_buf)) / buf_std

    def _run_tempo_and_phase_sweep(self, dt: float, is_strong_peak: bool) -> None:
        super()._run_tempo_and_phase_sweep(dt, is_strong_peak)
        if self.time_since_sweep != 0.0 or float(np.sqrt(np.mean(self.odf_buffer[-self.M:] ** 2))) < 1.0:
            return                                            # no new window: keep the last decision
        b = float(self.bpm)
        if b < self.MIN_BPM or b * 0.5 < self.bpm_min:
            self._half = False
            return
        buf_std = float(np.sqrt(np.dot(self.y_centered, self.y_centered))) + 1e-6
        self._half = self._match(b * 0.5, buf_std) > self.RATIO * self._match(b, buf_std)

    def _advance_speaker_flywheel(self, current_time: float, dt: float) -> None:
        super()._advance_speaker_flywheel(current_time, dt)
        if not self.is_beat:
            return
        speaker_offset = int(self.lookahead_seconds * self.odf_fps)
        c = max(0, min(self.odf_buffer_size - 1, (self.odf_buffer_size - 1) - speaker_offset))
        energy = float(np.max(self.kick_odf_buffer[max(0, c - 6):min(self.odf_buffer_size, c + 7)]))
        par = self._parity
        self._parity_energy[par] = self.PARITY_KEEP * self._parity_energy[par] + (1.0 - self.PARITY_KEEP) * energy
        self._parity = 1 - par
        if self.DROP_BEATS and self._half and self._parity_energy[par] < self._parity_energy[1 - par]:
            self.is_beat = False                              # the weaker of the two beats is not a beat at half tempo
            self.is_real_beat = False
            self.is_dropped_beat = False
            self.beat_count -= 1
