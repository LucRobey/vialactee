"""
music/TempoOctaveJudge.py - Reports half of a fast tempo when half of it fits the music nearly as well.

Promoted from the music lab on 2026-12-04 with the owner's approval
(research/scoreboard/runs/2026-12-04_octave_backbeat/PROPOSAL.md, work list M08). Slow songs played with eighth
notes (about 84 BPM) used to be reported at double tempo. The owner prefers the lowest plausible tempo: the beats
matter for the choreography, not the exact number.

Used by MultiBandOnsetAudioAnalyzer (the main analyzer), which calls `update_from()` right after each tempo sweep and
reports `effective_bpm` (what the Listener copies into `bpm`). Nothing the analyzer computes is changed: its own
tempo `bpm`, the beat phase, the flywheel and the beats stay as they were. While halved, the flywheel's
beats keep coming at the analyzer's rate; the planned beats of the main analyzer are halved too.

After each sweep that saw enough sound (onset RMS of the 5 s window at least 1), with B the analyzer's tempo and
p(x) the judge's own match score for tempo x (best correlation over phases of the triangular pulse train with the
faded, centred onset window):

    half  =  B >= MIN_BPM (KEEP_BPM once halved)  and  B/2 >= bpm_min  and  p(B/2) > RATIO * p(B)

The answers are averaged (TAU_S) and the choice is held between HALVE_ABOVE
and FULL_BELOW: a song near the limit used to jump between the two speeds (work_history/2026-12-26_hold_speed.md).
Both the reported tempo and the beats played (music/BeatPlanner.py) follow this one choice. On a song really at B a pulse train at B/2 still hits every other
beat, so p(B/2) sits near half of p(B); above RATIO the slow pulses fit better than that.

Real-time (AXIOM-02): reuses the analyzer's templates and score buffers; two dot products per sweep, no allocation.
"""
from __future__ import annotations

from typing import Any

import numpy as np

MIN_BPM: float = 140.0   # only a fast tempo may be halved (chosen as "fast", not fitted)
KEEP_BPM: float = 125.0  # once halved, it stays halved down to this tempo
RATIO: float = 0.55      # half tempo fits "nearly as well": its match above 55% of the tempo's (fitted on open tracks)
TAU_S: float = 10.0      # the answers of the sweeps are averaged over about this long,
HALVE_ABOVE: float = 0.7 # halved when more than this share of them says so,
FULL_BELOW: float = 0.3  # and full again when less than this share does
FPS: float = 60.0


class TempoOctaveJudge:
    """Decides, after each tempo sweep, whether the analyzer's tempo should be reported halved."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.half: bool = False
        self._share = 0.0        # running share of the sweeps that say half
        self._ticks = 0          # since the last sweep judged

    def report(self, bpm: float) -> float:
        """The tempo to report for the analyzer's tempo `bpm`."""
        return float(bpm * 0.5 if self.half else bpm)

    def update_from(self, analyzer: Any) -> None:
        """Call right after the analyzer's `_run_tempo_and_phase_sweep`; acts only when a sweep just ran."""
        self._ticks += 1
        if analyzer.time_since_sweep != 0.0:
            return                                            # no sweep this tick: keep the last decision
        if float(np.sqrt(np.mean(analyzer.odf_buffer[-analyzer.M:] ** 2))) < 1.0:
            self._ticks = 0
            return                                            # too quiet: the sweep stopped early, keep it too
        b = float(analyzer.bpm)
        fast = b >= (KEEP_BPM if self.half else MIN_BPM) and b * 0.5 >= analyzer.bpm_min
        says_half = False
        if fast:
            y = analyzer.y_centered
            norm = float(np.sqrt(np.dot(y, y))) + 1e-6
            says_half = _match(analyzer, b * 0.5, norm) > RATIO * _match(analyzer, b, norm)
        dt = self._ticks / FPS
        self._ticks = 0
        self._share += (float(says_half) - self._share) * min(1.0, dt / TAU_S)
        self.half = fast and self._share > (FULL_BELOW if self.half else HALVE_ABOVE)


def _match(analyzer: Any, bpm: float, norm: float) -> float:
    """The judge's score p(bpm): best correlation over phases, in the analyzer's own score buffer."""
    k = int(round(bpm))
    if k not in analyzer.templates:
        return 0.0
    p_buf = analyzer.p_scores_buffers[k]
    np.dot(analyzer.templates[k], analyzer.y_centered, out=p_buf)
    return float(np.max(p_buf)) / norm
