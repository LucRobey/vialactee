"""
research/experiments/models/StrictPresentAudioAnalyzer.py - Candidate of the music lab: the strict ear also votes on "is someone singing?".

Run research/scoreboard/runs/2026-12-29_strict_present (work list M53). With s the score of the two networks of music/VocalPresentSignal.py,
e the voice answer of the strict ear (both above 0: rather yes) and L the level of the voice that `vocal_level` is made of (0 to 1), 20 times
a second:

    vote = ( 2 s + e + 10 (L - 0.3) ) / 3
    vocal_present   becomes yes above ON, becomes no again below OFF
"""
from __future__ import annotations

from typing import Any

from music.FamilyEar import FamilyEar
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.VocalPresentSignal import VocalPresentSignal

ON: float = 2.45
OFF: float = 1.95


class PresentWithEars(VocalPresentSignal):
    """The ears have already listened when this one does, on the same ticks."""

    def __init__(self, ingestion: Any, lookahead_seconds: float, ear: FamilyEar, strict: FamilyEar) -> None:
        self._ear, self._strict = ear, strict
        super().__init__(ingestion, lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        self._yes = False

    def _listen(self, dt: float) -> None:
        super()._listen(dt)
        if self.stepped:
            level = 0.5 * (self._ear.voice_level + self._strict.voice_level)
            vote = (2.0 * self.score + float(self._strict.out[1]) + 10.0 * (level - 0.3)) / 3.0
            self._yes = vote > (OFF if self._yes else ON)
            self.on = self._yes


class StrictPresentAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose `vocal_present` also asks the ears."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._vocal_present = PresentWithEars(self.ingestion, self.lookahead_seconds, self._ear, self._strict_ear)
