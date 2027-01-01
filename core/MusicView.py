"""
core/MusicView.py - What the engine hears, kept for the Music Analyser page.

One line per picture, of the very values that the effects read for that picture (`listener.signals`). The page
asks for what is new a few times a second and misses nothing: a beat or a kick lasts one picture only.
Nothing is kept while no page is open, and a page that opens starts with an empty past.
"""
import math
import time
from typing import Any, Callable, Dict, List, Optional

import numpy as np

from music.api import MusicSignals

KEPT = 256              # pictures: 8 s at 30 a second
AT_ONCE = 60            # a page that comes back after a while gets the last 2 s
WATCHED_S = 5.0         # a page asked less than this long ago
SIGNALS = tuple(MusicSignals.__slots__)
# What the river of the page draws, in this order, after the time.
FLOW = ("vocal_level", "other_level", "bass_level", "drums_level", "loudness", "beat", "bar_position", "kick",
        "snare", "hat", "drop", "section_change")


class MusicView:
    def __init__(self, listener: Any, clock: Callable[[], float] = time.time) -> None:
        self._listener = listener
        self._clock = clock
        self.run = int(clock() * 1000)              # another number after a restart: the page starts again
        self._time = np.zeros(KEPT)
        self._flow = np.zeros((KEPT, len(FLOW)))
        self._count = 0
        self._asked = -math.inf

    def note(self) -> None:
        """Called once per picture, after the listener has published what it hears."""
        now = self._clock()
        if now - self._asked > WATCHED_S:
            return
        at, signals = self._count % KEPT, self._listener.signals
        self._time[at] = now
        for column, name in enumerate(FLOW):
            self._flow[at, column] = getattr(signals, name) or 0.0
        self._count += 1

    def since(self, run: Any, number: Any) -> Dict[str, Any]:
        """The pictures after `number` of this `run`, and everything that is heard now."""
        self._asked = self._clock()
        known = number if run == self.run and type(number) is int and 0 <= number <= self._count else 0
        first = max(known, self._count - AT_ONCE)
        listener, signals = self._listener, self._listener.signals
        return {
            "run": self.run,
            "number": self._count,
            "pictures": [self._picture(n % KEPT) for n in range(first, self._count)],
            "signals": {name: plain(getattr(signals, name)) for name in SIGNALS},
            "heard": bool(listener.sound_heard),
            "energy": plain(listener.context.energy),
            "next_beat": self._next_beat(),
        }

    def _picture(self, at: int) -> List[float]:
        return [round(float(self._time[at]), 3), *(round(float(v), 3) for v in self._flow[at])]

    def _next_beat(self) -> Optional[Dict[str, float]]:
        """The beat that comes, so that the page shows it on time and not when the news arrives."""
        listener = self._listener
        bpm = float(listener.bpm or 0.0)
        if not listener.sound_heard or not 20.0 < bpm < 400.0:
            return None
        period = 60.0 / bpm
        return {"at": round(self._clock() + (1.0 - float(listener.beat_phase)) * period, 3), "every": round(period, 4)}


def plain(value: Any) -> Any:
    """For JSON. An empty slot stays None: the engine does not know."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, np.bool_):
        return bool(value)
    number = float(value)
    return round(number, 3) if math.isfinite(number) else None
