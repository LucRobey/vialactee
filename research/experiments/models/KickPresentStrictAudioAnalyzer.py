"""
research/experiments/models/KickPresentStrictAudioAnalyzer.py - Candidate of the music lab: a stricter `kick_present`.

Run research/scoreboard/runs/2026-12-01_kick_present_strict (work list line M05).

Production says the kick is present when one kick falls in the 2 s before the instant and one in the 2 s after.
A few false kicks (about 0.6 a second in passages without a kick drum) are enough to keep it on. This candidate
asks for a steady supply instead: at least KP_NEED kicks in the KP_WINDOW_S seconds before the instant (the
instant included) and at least KP_NEED in the KP_WINDOW_S seconds after it. Real kick passages give 1.2 to 2.4
kicks a second, so 3 in 3 s (one a second) keeps them and drops most of the false ones.

Same kicks as production: the kick times found by music/BandKickSignals.py at arrival time (private fields
`_k_times`, `_k_count` of `self._band_kick`, read only; at promotion this becomes a proper hand-over). The `kick`
slot and every other slot are left as production wrote them. Speaker time: the instant decided is the one the
speakers play now, `lookahead_seconds` behind the newest audio, so the kicks of the next KP_WINDOW_S seconds are
already known. The slot stays None while production's own `kick_present` is None (before the music reaches the
speakers).

Real-time (AXIOM-02): three integer pointers moving forward, no array created per tick.
"""
from __future__ import annotations

from music.BandKickSignals import KICK_QUEUE
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer

KP_WINDOW_S: float = 3.0   # look this far before and after the instant
KP_NEED: int = 3           # kicks needed on each side (one a second on average)


class KickPresentStrictAudioAnalyzer(MultiBandOnsetAudioAnalyzer):
    """Main analyzer; `kick_present` needs KP_NEED kicks in the KP_WINDOW_S seconds on each side."""

    _kp_lo = _kp_mid = _kp_hi = 0                       # start values; reset() puts them back

    def reset(self) -> None:
        super().reset()
        self._kp_lo = 0     # first kick later than (speaker instant - window)
        self._kp_mid = 0    # first kick later than the speaker instant
        self._kp_hi = 0     # first kick later than (speaker instant + window)

    def detect_band_peaks(self, current_time: float, dt: float, fps_ratio: float) -> None:
        super().detect_band_peaks(current_time, dt, fps_ratio)
        sig = self.signals
        if sig is None or sig.kick_present is None:
            return
        bk = self._band_kick
        times, count = bk._k_times, bk._k_count
        if count < self._kp_hi:                        # the kick finder was reset under us
            self._kp_lo = self._kp_mid = self._kp_hi = 0
        oldest = count - KICK_QUEUE                    # kicks before this index are overwritten in the queue
        if self._kp_lo < oldest:
            self._kp_lo = oldest
        if self._kp_mid < self._kp_lo:
            self._kp_mid = self._kp_lo
        if self._kp_hi < self._kp_mid:
            self._kp_hi = self._kp_mid

        instant = current_time - self.lookahead_seconds
        start, end = instant - KP_WINDOW_S, instant + KP_WINDOW_S
        while self._kp_lo < count and times[self._kp_lo % KICK_QUEUE] <= start:
            self._kp_lo += 1
        while self._kp_mid < count and times[self._kp_mid % KICK_QUEUE] <= instant:
            self._kp_mid += 1
        while self._kp_hi < count and times[self._kp_hi % KICK_QUEUE] <= end:
            self._kp_hi += 1
        before = self._kp_mid - self._kp_lo            # kicks in (instant - window, instant]
        after = self._kp_hi - self._kp_mid             # kicks in (instant, instant + window]
        sig.kick_present = bool(before >= KP_NEED and after >= KP_NEED)
