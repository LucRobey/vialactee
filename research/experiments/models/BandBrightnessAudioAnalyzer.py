"""
research/experiments/models/BandBrightnessAudioAnalyzer.py - Candidate of the music lab: the `brightness` slot.

PROMOTED on 2026-11-29 with the owner's approval (run research/scoreboard/runs/2026-11-29_brightness_bands, work
list line M02). Its rule now lives in music/BrightnessSignal.py and is written by the main analyzer. This class is
therefore the production model under the candidate's name: it is kept so that the run's records and tests can still
be replayed by name. Do not add code here; a new idea is a new candidate.

The code as it was graded is kept in research/scoreboard/runs/2026-11-29_brightness_bands/candidate_as_graded.py.
"""
from __future__ import annotations

from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer


class BandBrightnessAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """The main analyzer: the `brightness` slot was promoted into it (music/BrightnessSignal.py)."""
