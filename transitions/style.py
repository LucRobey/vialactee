"""
transitions/style.py - How much the style of the music counts in the draw of the modes.

Asked by the owner on 2027-01-01: the style steers which modes come up, never what a mode does; not rigid, still random.

    weight of a mode = its weight without style * exp(STRENGTH * lean)
    lean             -2 (rock) .. 0 (fits everything) .. 2 (electronic), from `style` in config/modes.json. On rock its sign
                     is turned over. An exception gives the value to use for one style, as it is: 2 = often, -2 = rarely.

- No mode ever drops to zero: between the most and the least favoured, a factor of exp(4 * STRENGTH), about 16.
- Pop, other, an unknown style, and a mode without a lean: a factor of 1. Pop is almost never recognised (music/StyleSignal.py).
- Every change uses the style known at that moment, also the one at a new song, where it is still the style of the song
  before: most of the time the music stays in one style (owner). Style never causes a change by itself.
"""
import math
from typing import Dict, Iterable, Optional, Tuple

from transitions.api import ModeProfile

STRENGTH: float = 0.7
SIGN: Dict[str, float] = {"rock and roll": -1.0, "electro": 1.0, "techno": 1.0}


class StyleLean:
    """The style heard, and what it does to each mode."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.heard: str = ""
        self._modes: Dict[str, ModeProfile] = {}
        self._any = False

    def set_modes(self, modes: Iterable[ModeProfile]) -> None:
        self._modes = {m.name: m for m in modes}
        self._any = any(m.style or m.style_exceptions for m in self._modes.values())    # whole-room modes have none

    @property
    def state(self) -> str:
        """"on", or why the style does not count: "off", "no_effect"."""
        if not self.enabled:
            return "off"
        return "on" if self._any and self.heard in SIGN else "no_effect"

    def log_weights(self) -> Dict[str, float]:
        """{mode: log of its factor}, empty when the style does not count."""
        if self.state != "on":
            return {}
        return {name: STRENGTH * self._lean(m, self.heard) for name, m in self._modes.items()}

    @staticmethod
    def _lean(mode: ModeProfile, style: str) -> float:
        value: Optional[float] = dict(mode.style_exceptions).get(style)
        return SIGN[style] * mode.style if value is None else value


def factors(log_weights: Dict[str, float], modes: Iterable[str]) -> Tuple[Tuple[str, float], ...]:
    """((mode, factor), ...), each mode once: why these modes were drawn."""
    return tuple((m, round(math.exp(log_weights.get(m, 0.0)), 2)) for m in dict.fromkeys(modes))
