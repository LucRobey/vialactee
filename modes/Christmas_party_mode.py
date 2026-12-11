"""Christmas Party: all the Christmas modes in turn, 32 seconds each, with a short fade between two.

Lead: level. A Christmas mode (theme "christmas" in config/modes.json).
Christmas_street_mode and Christmas_tree_meter_mode, two of the turns, read kick, kick_present and no_beat from listener.signals, each with a
fallback. None of these signals is rated by the owner yet.
"""
from typing import Any, Dict, List

import numpy as np

from modes.Mode import Mode
from modes.Advent_calendar_mode import Advent_calendar_mode
from modes.Candles_mode import Candles_mode
from modes.Christmas_stars_mode import Christmas_stars_mode
from modes.Christmas_street_mode import Christmas_street_mode
from modes.Christmas_tree_meter_mode import Christmas_tree_meter_mode
from modes.Christmas_trees_mode import Christmas_trees_mode
from modes.Fireplace_mode import Fireplace_mode
from modes.Grinch_mode import Grinch_mode
from modes.Northern_lights_mode import Northern_lights_mode
from modes.Rudolph_mode import Rudolph_mode
from modes.Santa_sleigh_mode import Santa_sleigh_mode
from modes.Santa_train_mode import Santa_train_mode
from modes.Snow_globe_mode import Snow_globe_mode
from modes.Snowball_fight_mode import Snowball_fight_mode

TURNS = (Santa_train_mode, Christmas_trees_mode, Snowball_fight_mode, Northern_lights_mode, Grinch_mode, Christmas_street_mode,
         Santa_sleigh_mode, Christmas_stars_mode, Fireplace_mode, Rudolph_mode, Snow_globe_mode, Christmas_tree_meter_mode,
         Candles_mode, Advent_calendar_mode)
TURN_S, FADE_S = 32.0, 0.8          # long enough for the longest story (Santa's Sleigh, 27.5 s)


class Christmas_party_mode(Mode):
    """Christmas Party. Lead: level."""

    IS_GLOBAL = True
    LEAD = "level"
    SECONDARY: tuple = ()

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any, indexes: List[int],
                 rgb_list: np.ndarray, infos: Dict[str, Any]) -> None:
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)
        self.modes = [cls(cls.__name__, segment_name, listener, leds, indexes, rgb_list, infos) for cls in TURNS]
        self.turn, self.age = 0, 0.0

    def bind_segment_geometry(self, *args: Any, **kwargs: Any) -> None:
        for mode in self.modes:
            mode.bind_segment_geometry(*args, **kwargs)

    def start(self) -> None:
        super().start()
        self.turn, self.age = 0, 0.0
        self.modes[0].start()

    def run(self) -> None:
        self.age += min(0.1, self.dt)
        if self.age >= TURN_S:
            self.age = 0.0
            self.turn = (self.turn + 1) % len(self.modes)
            self.modes[self.turn].start()
        self.modes[self.turn].render(buffer=self.rgb_list)
        seen = min(1.0, self.age / FADE_S, (TURN_S - self.age) / FADE_S)
        seen *= self.transition_scale
        if seen < 1.0:
            np.multiply(self.rgb_list, max(0.0, seen), out=self.rgb_list, casting="unsafe")
