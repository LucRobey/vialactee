"""
modes/Bar_clock_mode.py
Cast global mode: the chandelier counts the music (beat in bar, bar in phrase, phrase boundary).
Lead: beat
Secondary: transient

Heard signals (listener.signals, through utils/heard.py): kick, kick_present, no_beat; none of them is
rated by the owner yet. Through Cast_mode_base: a slow timer while there is no beat to follow.
While `kick` is empty the mode behaves as it did without them.
"""

from typing import Any, Dict, List

from modes.Cast_mode_base import Cast_mode_base
from utils.cast import OFF, SLOT_CANOPY, SLOT_PILLAR, SLOT_RUNG
from utils.room import CANOPY, PILLAR, Cast, Part


class Bar_clock_mode(Cast_mode_base):
    """
    Bar Clock: the pillars from left to right = beat 1..4 of the bar, rungs = bars 1..4 of the phrase
    (accumulating, from the floor up), canopy = the first beat of every phrase.
    More than four pillars or rungs share the counts, neighbours together. Three pillars count 1, 2, 3, 2.
    Lead: beat (the count itself)
    Secondary: transient (drop_hit re-strikes every lit fixture with a white crest)
    """

    LEAD: str = "beat"
    SECONDARY: tuple = ("transient",)
    DEFAULT_LOOK: str = "snap"

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any,
                 indexes: List[int], rgb_list: Any, infos: Dict[str, Any]) -> None:
        self.show_rungs: bool = bool(infos.get("show_rungs", True))
        self._beat: int = 0
        self._bar_in_phrase: int = 0
        self._phrase_beat: bool = True
        self._beats_of: Dict[str, tuple] = {}
        self._bar_of: Dict[str, int] = {}
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)

    def cast_settings(self) -> List[Dict[str, Any]]:
        return [
            {
                "key": "show_rungs",
                "label": "Count Bars on Rungs",
                "valueType": "boolean",
                "default": True,
                "attr": "show_rungs",
            },
        ]

    def on_cast(self, cast: Cast) -> None:
        n = len(cast.pillars)
        self._beats_of = {key: (0,) if n == 1 else ((0,), (1, 3), (2,))[i] if n == 3 else (0, 2) if n == 2 and i == 0
                          else (1, 3) if n == 2 else (i * 4 // n,) for i, key in enumerate(cast.pillars)}
        self._bar_of = {key: i * 4 // len(cast.rung_order) for i, key in enumerate(cast.rung_order)}

    def on_step(self, clock: Any) -> None:
        self._beat = clock.beat_in_bar
        self._bar_in_phrase = clock.bar % 4
        self._phrase_beat = clock.step_in_phrase == 0

    def on_frame(self, ctx: Any) -> None:
        if self.drop_hit:
            self.request_restrike()

    def part_slot(self, part: Part) -> int:
        if part.family == PILLAR:
            return SLOT_PILLAR if self._beat in self._beats_of[part.key] else OFF
        if part.family == CANOPY:
            return SLOT_CANOPY if self._phrase_beat else OFF
        return SLOT_RUNG if self.show_rungs and self._bar_of[part.key] <= self._bar_in_phrase else OFF


BarClock = Bar_clock_mode
