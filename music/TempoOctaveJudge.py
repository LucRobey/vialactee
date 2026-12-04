"""
music/TempoOctaveJudge.py - Reports half of a fast tempo when half of it fits the music nearly as well.

Promoted from the music lab on 2026-12-04 with the owner's approval
(research/scoreboard/runs/2026-12-04_octave_backbeat/PROPOSAL.md, work list M08). Slow songs played with eighth
notes (about 84 BPM) used to be reported at double tempo. The owner prefers the lowest plausible tempo: the beats
matter for the choreography, not the exact number.

Used by MultiBandOnsetAudioAnalyzer (the main analyzer), which calls `update_from()` right after each tempo sweep and
reports `effective_bpm` (what the Listener copies into `bpm`). Nothing the analyzer computes is changed: its own
tempo `bpm`, the beat phase, the flywheel and the beats stay as they were. While halved, the beats keep coming at
the analyzer's rate, so they fall twice per reported beat (eighth notes against the reported quarter notes).

After each sweep that saw enough sound (onset RMS of the 5 s window at least 1), with B the analyzer's tempo and
p(x) the judge's own match score for tempo x (best correlation over phases of the triangular pulse train with the
faded, centred onset window):

    half  =  B >= MIN_BPM  and  B/2 >= bpm_min  and  p(B/2) > RATIO * p(B)

The decision is kept until the next such sweep. On a song really at B a pulse train at B/2 still hits every other
beat, so p(B/2) sits near half of p(B); above RATIO the slow pulses fit better than that.

Real-time (AXIOM-02): reuses the analyzer's templates and score buffers; two dot products per sweep, no allocation.
"""
from __future__ import annotations

from typing import Any

import numpy as np

MIN_BPM: float = 140.0   # only a fast tempo may be halved (chosen as "fast", not fitted)
RATIO: float = 0.55      # half tempo fits "nearly as well": its match above 55% of the tempo's (fitted on open tracks)


class TempoOctaveJudge:
    """Decides, after each tempo sweep, whether the analyzer's tempo should be reported halved."""

    def __init__(self) -> None:
        self.half: bool = False

    def reset(self) -> None:
        self.half = False

    def report(self, bpm: float) -> float:
        """The tempo to report for the analyzer's tempo `bpm`."""
        return float(bpm * 0.5 if self.half else bpm)

    def update_from(self, analyzer: Any) -> None:
        """Call right after the analyzer's `_run_tempo_and_phase_sweep`; acts only when a sweep just ran."""
        if analyzer.time_since_sweep != 0.0:
            return                                            # no sweep this tick: keep the last decision
        if float(np.sqrt(np.mean(analyzer.odf_buffer[-analyzer.M:] ** 2))) < 1.0:
            return                                            # too quiet: the sweep stopped early, keep it too
        b = float(analyzer.bpm)
        if b < MIN_BPM or b * 0.5 < analyzer.bpm_min:
            self.half = False
            return
        y = analyzer.y_centered
        norm = float(np.sqrt(np.dot(y, y))) + 1e-6
        self.half = _match(analyzer, b * 0.5, norm) > RATIO * _match(analyzer, b, norm)


def _match(analyzer: Any, bpm: float, norm: float) -> float:
    """The judge's score p(bpm): best correlation over phases, in the analyzer's own score buffer."""
    k = int(round(bpm))
    if k not in analyzer.templates:
        return 0.0
    p_buf = analyzer.p_scores_buffers[k]
    np.dot(analyzer.templates[k], analyzer.y_centered, out=p_buf)
    return float(np.max(p_buf)) / norm
