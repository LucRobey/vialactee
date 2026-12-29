"""
research/experiments/models/StrictEarAudioAnalyzer.py - Candidate of the music lab: a second ear, strict about false voices.

Run research/scoreboard/runs/2026-12-29_strict_ear (work list M52). The strict ear has the shape of music/FamilyEar.py and learned from the
same songs, but a level given where nobody sings cost it 12 times more:

    vocal_level = (level of the ear + level of the strict ear) / 2
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from music.FamilyEar import FamilyEar
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.VocalLevelSignal import VocalLevelSignal
from music.VocalPresentSignal import _load, _Memory, _Patterns

NET = Path(__file__).resolve().parents[2] / "scoreboard" / "runs" / "2026-12-29_strict_ear" / "net.npz"


class StrictEar(FamilyEar):
    """The strict ear listens with the ordinary one; `voice_level` is the mean of both."""

    def __init__(self, ingestion: Any, ear: FamilyEar) -> None:
        super().__init__(ingestion)
        net = _load(NET)
        self._mean, self._scale, self._memory = net["mean"], net["scale"], _Memory(net)
        self._w, self._b = net["all_w"], net["all_b"]
        self._f1, self._f2 = _Patterns(net["c1_w"], net["c1_b"], 120, 3), _Patterns(net["c2_w"], net["c2_b"], 40, 4)
        self._ear = ear

    @property
    def voice_level(self) -> float:
        return 0.5 * (self._ear.voice_level + min(1.0, max(0.0, float(self.out[4]))))


class StrictVocalLevel(VocalLevelSignal):
    """`vocal_level` from the two ears. The strict one is heard here, once per tick, after the ordinary one."""

    def __init__(self, ingestion: Any, ear: FamilyEar, lookahead_seconds: float) -> None:
        self.strict = StrictEar(ingestion, ear)
        super().__init__(self.strict, lookahead_seconds)

    def reset(self) -> None:
        super().reset()
        self.strict.reset()

    def update(self, now: float, dt: float, signals: Any) -> None:
        self.strict.listen(dt)
        super().update(now, dt, signals)


class StrictEarAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer, whose voice level also asks the strict ear."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._vocal_level = StrictVocalLevel(self.ingestion, self._ear, self.lookahead_seconds)
