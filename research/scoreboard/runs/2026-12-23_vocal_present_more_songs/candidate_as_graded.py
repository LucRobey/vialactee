"""Candidate of the second `vocal_present` run (work list M39): the network of VocalPresentAudioAnalyzer.py, learned from 150 songs instead of 59.

Same formulas, other weights (VocalPresentMoreNet.npz: 49 songs of the music folder, the ten open songs, 91 songs of the Jamendo corpus for singing
voice detection, CC BY 4.0, https://zenodo.org/records/2585988), and one threshold: on when p > 1.5, off when not.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from research.experiments.models.VocalPresentAudioAnalyzer import VocalPresent


class VocalPresentMore(VocalPresent):
    NET = Path(__file__).with_name("VocalPresentMoreNet.npz")
    ON, OFF = 1.5, 1.5


class VocalPresentMoreAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer plus the `vocal_present` slot."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._vocal_present = VocalPresentMore(self.ingestion, self.lookahead_seconds)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        self._vocal_present.update(current_time, dt, self.signals)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_vocal_present"):                 # the base class resets once before this one is built
            self._vocal_present.reset()
