"""
modes/Construction_mode.py
Cast global mode: the chandelier assembles itself one part per beat, holds, blacks out, rebuilds.
Lead: beat
Secondary: transient

Heard signals (listener.signals, through utils/heard.py): kick, kick_present, no_beat; none of them is
rated by the owner yet. Through Cast_mode_base: a slow timer while there is no beat to follow.
While `kick` is empty the mode behaves as it did without them.
"""

from typing import Any, Dict, List

from modes.Cast_mode_base import Cast_mode_base
from utils.cast import OFF
from utils.room import CANONICAL_PARTS, Cast, Part

PHRASE_STEPS: int = 16


class Construction_mode(Cast_mode_base):
    """
    Construction: each step switches on the next part in architectural build order
    (core pillars -> low rungs -> outer pillars -> mid rungs -> wings -> crown), holds the full
    chandelier, blacks out on the last step of the phrase, and starts again. With many strips, several
    come together, so that the chandelier is always complete before the end of the phrase.
    Lead: beat (one part per step)
    Secondary: transient (drop_hit re-strikes every lit fixture)
    """

    LEAD: str = "beat"
    SECONDARY: tuple = ("transient",)
    DEFAULT_LOOK: str = "neon"

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any,
                 indexes: List[int], rgb_list: Any, infos: Dict[str, Any]) -> None:
        self.blackout_steps: float = float(infos.get("blackout_steps", 1.0))
        self._built: int = 0
        self._dark: bool = False
        self._steps: int = CANONICAL_PARTS
        self._parts: int = CANONICAL_PARTS
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)

    def cast_settings(self) -> List[Dict[str, Any]]:
        return [
            {
                "key": "blackout_steps",
                "label": "Blackout Beats",
                "valueType": "number",
                "min": 0.0,
                "max": 4.0,
                "default": 1.0,
                "step": 1.0,
                "attr": "blackout_steps",
            },
        ]

    def on_cast(self, cast: Cast) -> None:
        self._parts = len(cast.build)
        self._steps = min(CANONICAL_PARTS, self._parts)

    def on_step(self, clock: Any) -> None:
        k = clock.step_in_phrase
        dark = max(0, min(4, int(round(self.blackout_steps))))
        self._dark = k >= PHRASE_STEPS - dark
        self._built = min(self._steps, k + 1)

    def on_frame(self, ctx: Any) -> None:
        if self.drop_hit:
            self.request_restrike()

    def part_slot(self, part: Part) -> int:
        if self._dark or part.order * self._steps // self._parts >= self._built:
            return OFF
        return part.family


Construction = Construction_mode
