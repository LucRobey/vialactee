"""
modes/Flip_flop_mode.py
Cast global mode: every mirror pair shows one side; the sides flip on every beat (checkerboard).
Lead: beat
Secondary: transient

Heard signals (listener.signals, through utils/heard.py): kick, kick_present, no_beat; none of them is
rated by the owner yet. Through Cast_mode_base: a slow timer while there is no beat to follow.
While `kick` is empty the mode behaves as it did without them.
"""

from typing import Any, Dict, List

from modes.Cast_mode_base import Cast_mode_base
from utils.cast import OFF
from utils.room import Part


class Flip_flop_mode(Cast_mode_base):
    """
    Flip-Flop: the mirror pairs (left and right partners of the same group) act as binary switches.
    Neighbouring pairs sit in opposite phase, so the chandelier shows a left/right checkerboard that
    toggles on every step; a part with no partner lights on the first beat of each bar.
    Lead: beat (the flip)
    Secondary: transient (drop_hit re-strikes every lit fixture)
    """

    LEAD: str = "beat"
    SECONDARY: tuple = ("transient",)
    DEFAULT_LOOK: str = "snap"

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any,
                 indexes: List[int], rgb_list: Any, infos: Dict[str, Any]) -> None:
        self.checker: bool = bool(infos.get("checker", True))
        self._step: int = 0
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)

    def cast_settings(self) -> List[Dict[str, Any]]:
        return [
            {
                "key": "checker",
                "label": "Checkerboard (alternate pairs)",
                "valueType": "boolean",
                "default": True,
                "attr": "checker",
            },
        ]

    def on_step(self, clock: Any) -> None:
        self._step = clock.step

    def on_frame(self, ctx: Any) -> None:
        if self.drop_hit:
            self.request_restrike()

    def part_slot(self, part: Part) -> int:
        if part.pair < 0:   # the crown
            return part.family if self._step % 4 == 0 else OFF
        lit_side = (self._step + (part.pair if self.checker else 0)) % 2
        return part.family if part.side == lit_side else OFF


FlipFlop = Flip_flop_mode
