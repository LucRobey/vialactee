"""
research/experiments/models/FalseVoicesAudioAnalyzer.py - Candidate of the music lab: fewer voices heard where there is none.

Run research/scoreboard/runs/2026-12-29_false_voices (work list M51). With s the score of the two networks of
music/VocalPresentSignal.py (above 0: rather yes) and e the voice answer of music/FamilyEar.py, 20 times a second:

    vocal_present = (2 s + e) / 3 > VOTE                                     three networks vote instead of two
    vocal_level   = level of the ear * sigmoid((s - FROM) / SOFT)            the level goes down when the two others hear no voice
"""
from __future__ import annotations

import math
from typing import Any

from music.FamilyEar import FamilyEar
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.VocalLevelSignal import VocalLevelSignal
from music.VocalPresentSignal import VocalPresentSignal

VOTE: float = 1.7
FROM: float = -3.0
SOFT: float = 1.5


class PresentByVote(VocalPresentSignal):
    def __init__(self, ingestion: Any, lookahead_seconds: float, ear: FamilyEar) -> None:
        self._ear = ear
        super().__init__(ingestion, lookahead_seconds)

    def _listen(self, dt: float) -> None:
        super()._listen(dt)
        if self.stepped:
            self.on = (2.0 * self.score + float(self._ear.out[1])) / 3.0 > VOTE


class CheckedEar:
    """The ear, whose level of the voice goes down when the two networks of `vocal_present` hear none."""

    def __init__(self, ear: FamilyEar, voice: VocalPresentSignal) -> None:
        self._ear, self._voice = ear, voice

    @property
    def available(self) -> bool:
        return self._ear.available

    @property
    def stepped(self) -> bool:
        return self._ear.stepped

    @property
    def voice_level(self) -> float:
        z = min(50.0, max(-50.0, (self._voice.score - FROM) / SOFT))
        return self._ear.voice_level / (1.0 + math.exp(-z))


class FalseVoicesAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose voice signals check each other."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._vocal_present = PresentByVote(self.ingestion, self.lookahead_seconds, self._ear)
        self._vocal_level = VocalLevelSignal(CheckedEar(self._ear, self._vocal_present), self.lookahead_seconds)
