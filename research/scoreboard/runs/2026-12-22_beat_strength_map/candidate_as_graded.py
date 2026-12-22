"""Candidate of run 2026-12-22_beat_strength_map (work list M22): `beat_strength` on a narrower scale.

Production (music/BeatStrengthSignal.py) places the largest low rise m near an instant under the song's loud hits ref,
in dB, and reads 0 at 20 dB under and 1 at 3 dB under. Here 0 is reached at 12 dB under; 1 stays at 3 dB under:

    value = clip((m - ref + 12) / 9, 0, 1)

so a soft beat reads clearly lower than a hard one. Everything before the scale is production's, unchanged. Both scales
reach 1 at the same level and the new zero lies inside production's range, so the new value follows exactly from
production's; no second measurement is needed.
"""
from __future__ import annotations

from typing import Any

from music.BeatStrengthSignal import FLOOR_DB, FULL_DB, BeatStrengthSignal
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

NEW_FLOOR_DB: float = -12.0     # this far under the reference reads 0 (production: -20)


class MapBeatStrengthSignal(BeatStrengthSignal):
    """Production's beat strength, reading 0 from NEW_FLOOR_DB under the reference."""

    def _value(self, a: int) -> float:
        under = FLOOR_DB + (FULL_DB - FLOOR_DB) * super()._value(a)      # dB under the reference, held in -20..-3
        return max(0.0, (under - NEW_FLOOR_DB) / (FULL_DB - NEW_FLOOR_DB))


class MapBeatStrengthAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Production model with the narrower `beat_strength` scale (M22)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._beat_strength = MapBeatStrengthSignal(self.lookahead_seconds)
