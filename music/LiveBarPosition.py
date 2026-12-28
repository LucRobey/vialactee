"""
music/LiveBarPosition.py - `bar_position` when the sound is live: the beats are judged once they have been heard.

music/BarPositionSignal.py judges a beat at the instant it plays, from the music up to two beats after it. With the 5 s
look-ahead that music is known. With live sound (music/LiveBeatPlanner.py) it has not happened yet: no beat was ever
judged, and the signal stayed at 1. Here the count moves on at each beat played, and the evidence of a beat is added
as soon as the music it needs is heard, on the position that the count has moved to since. The evidence, the tracker
and the habit are those of BarPositionSignal.

- Heard: the sound of a beat played now arrives `lead` seconds later, the delay that LiveBeatPlanner makes up for.
- Two beats after that, the beat is judged, once.
- The signal is 0, not known, until KNOWN_AFTER beats are judged.

Scores: work_history/2026-12-28_live_bar_position.md. Real-time (AXIOM-02): arrays made in __init__.
"""
from __future__ import annotations

from typing import Any, Optional

import numpy as np

from music.BarPositionSignal import (CAP_S, FPS, HABIT_BEATS, INSERT_R, NOTE_BEATS, RESET_S, SKIP_R, W_HABIT, BarPositionSignal)
from music.LiveBeatPlanner import LIVE_BELOW_S

WAITING: int = 8        # beats played and not judged yet
KNOWN_AFTER: int = 8    # beats judged before the position is told


def make_bar_position(lookahead_seconds: float) -> BarPositionSignal:
    """The bar count for this look-ahead: judging beats once heard when the sound is live, at once otherwise."""
    return (LiveBarPosition if float(lookahead_seconds) < LIVE_BELOW_S else BarPositionSignal)(lookahead_seconds)


class LiveBarPosition(BarPositionSignal):

    def __init__(self, lookahead_seconds: float) -> None:
        self._sound_at = np.zeros(WAITING)                 # when the sound of each waiting beat arrives
        self._sound_count = np.zeros(WAITING, dtype=np.int64)      # the count at that beat
        self.lead = 0.0                                    # seconds between a beat played and its sound
        super().__init__(lookahead_seconds)

    def _new_count(self) -> None:
        super()._new_count()
        self._count = 0                                    # positions moved on since the count started
        self._first = self._waiting = self._judged = 0

    # ------------------------------------------------------------------ one beat

    def _played(self, now: float, lead: float) -> None:
        """A beat is played: the count moves on."""
        if self._last is not None and now - self._last > RESET_S:
            self._new_count()
        if self._last is not None:
            gap = (now - self._last) * FPS
            self._gaps[self._ngaps % len(self._gaps)] = gap
            self._ngaps += 1
            r = gap / self._usual_gap()
            step = 0 if r < INSERT_R else (2 if r > SKIP_R else 1)
            self._move(self._S, self._tmp, step)
            self._move(self._S8, self._tmp8, step)
            self._fade(self._H, self._tmp, step)
            self._fade(self._H8, self._tmp8, step)
            self._count += step
        self._last = now
        if self._waiting == WAITING:                       # never judged: no sound came
            self._first, self._waiting = (self._first + 1) % WAITING, WAITING - 1
        at = (self._first + self._waiting) % WAITING
        self._sound_at[at], self._sound_count[at] = now + lead, self._count
        self._waiting += 1

    def _judge_heard(self, now: float) -> None:
        """Add the evidence of the beats whose two next beats are heard."""
        h = int(self._usual_gap())
        while self._waiting and now >= float(self._sound_at[self._first]) + (NOTE_BEATS * h + 1) / FPS:
            if self._features(self._n - 1 - int(round((now - float(self._sound_at[self._first])) * FPS)), h):
                self._learn()
                self._evidence()
                self._add(self._count - int(self._sound_count[self._first]))
                self._judged += 1
            self._first, self._waiting = (self._first + 1) % WAITING, self._waiting - 1

    def _add(self, moved: int) -> None:
        """Evidence of a beat, on the positions that the count has moved to since that beat."""
        for p in range(4):
            v = float(self._e[p])
            self._S[(p + moved) % 4] += v
            self._H[(p + moved) % 4] += v / HABIT_BEATS
            self._S8[(2 * p + moved) % 8] += v
            self._H8[(2 * p + moved) % 8] += v / HABIT_BEATS
        np.maximum(self._S, self._S.max() - CAP_S, out=self._S)
        np.maximum(self._S8, self._S8.max() - CAP_S, out=self._S8)

    def _show(self) -> None:
        """The best position now; 0 while too few beats are judged."""
        S, H, look = (self._S8, self._H8, self._look8) if self.half else (self._S, self._H, self._look)
        np.multiply(H, 2.0 * W_HABIT if self.half else W_HABIT, out=look)
        look += S
        self._pos = int(np.argmax(look)) * 4 // len(look) + 1 if self._judged >= KNOWN_AFTER else 0

    # ------------------------------------------------------------------ per tick

    def update(self, now: float, dt: float, rises: Any, levels: Any, is_beat: bool, phase: float, bpm: float,
               signals: Any, notes: Optional[Any] = None) -> None:
        self._store(now, rises, levels, notes)
        self._judge_heard(now)
        if is_beat:
            self._played(now, self.lead)
            self._show()
        if signals is not None:
            signals.bar_position = self._pos

    def update_from(self, analyzer: Any, now: float, dt: float) -> None:
        self.lead = getattr(analyzer._beats, "_lead", 0.0)
        super().update_from(analyzer, now, dt)
