"""
modes/Mosaic_mode.py
Cast global mode: on every beat one random strip either switches on or changes colour, and stays.
Lead: beat

Heard signals (listener.signals, through utils/heard.py): kick, kick_present, no_beat; none of them is
rated by the owner yet. Through Cast_mode_base: a slow timer while there is no beat to follow.
While `kick` is empty the mode behaves as it did without them.
"""

from typing import Any, Dict, List, Tuple

from modes.Cast_mode_base import Cast_mode_base
from utils.cast import OFF, mix_index
from utils.room import CANONICAL_PARTS, Cast, Part

COLOR_SLOTS: int = 3   # mood_colors primary / secondary / accent


class Mosaic_mode(Cast_mode_base):
    """
    Mosaic: the calmest cast rule. Strips that are on stay on. On each beat exactly one random
    strip changes: if it was dark it switches on, otherwise it takes a new palette colour.
    A chandelier of many strips changes more of them on a beat, or it would take minutes to fill.
    No other music reaction (no flashes, no drop effect); the chandelier slowly fills, then keeps
    re-colouring one strip per beat. It restarts dark after silence (Law 1.5).
    Lead: beat (one change per step)
    """

    LEAD: str = "beat"
    SECONDARY: tuple = ()
    DEFAULT_LOOK: str = "steady"

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any,
                 indexes: List[int], rgb_list: Any, infos: Dict[str, Any]) -> None:
        self._slots: Dict[str, int] = {}
        self._all: Tuple[str, ...] = ()
        self._last: str = ""
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)

    def on_cast(self, cast: Cast) -> None:
        self._all = cast.all
        self._slots = {seg: OFF for seg in cast.all}

    def on_reset(self) -> None:
        for seg in self._all:
            self._slots[seg] = OFF
        self._last = ""

    def on_step(self, clock: Any) -> None:
        for turn in range(max(1, round(len(self._all) / CANONICAL_PARTS))):
            self._change_one(clock.step, 11 + 100 * turn)

    def _change_one(self, step: int, salt: int) -> None:
        # Deterministic "random" (Cast Law C5): every segment instance makes the same pick.
        n = len(self._all)
        pick = mix_index(step, salt, n)
        if n > 1 and self._all[pick] == self._last:
            pick = (pick + 1 + mix_index(step, 5, n - 1)) % n
        seg = self._last = self._all[pick]
        current = self._slots[seg]
        if current == OFF:
            self._slots[seg] = mix_index(step, 3, COLOR_SLOTS)
        else:
            self._slots[seg] = (current + 1 + mix_index(step, 7, COLOR_SLOTS - 1)) % COLOR_SLOTS

    def part_slot(self, part: Part) -> int:
        return self._slots.get(part.key, OFF)


Mosaic = Mosaic_mode
