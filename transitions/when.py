"""
transitions/when.py - When an effect or a transition comes up: what the music does to its chance.

Asked by the owner on 2027-01-01. Each one has a place on a map (`When`, transitions/api.py): the style and the energy of the
music that suit it. The place steers which ones come up, never what they do; not rigid, still random.

    chance = its chance without the music * exp(STRENGTH * (lean + energy))
    lean     -2 (rock) .. 2 (electronic); on rock its sign is turned over. `techno`, when given, replaces it for techno alone.
    energy   1 when both the place and the moment are strong, or both calm; -1 when they are opposite; 0 otherwise.

- Nothing ever drops to zero: between the most and the least favoured, a factor of exp(6 * STRENGTH), about 67.
- One of them alone never takes more than LARGEST_SHARE of the draws for what the music does (Hyper Strobe took 28 % on
  strong electronic music). A scene that asks for it often can still give it more.
- Pop, other and an unknown style have no lean. Pop is almost never recognised (music/StyleSignal.py).
- Every change uses the music of that moment. The music's style or energy never causes a change by itself.
"""
import math
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from transitions.api import MusicSnapshot, When
from transitions.catalog import CATALOG
from transitions.walk import TECHNIQUE as WALK

STRENGTH: float = 0.7
LARGEST_SHARE: float = 0.18
FEW: float = 2.5                # with few choices, the limit is this many times an equal share
SIGN: Dict[str, float] = {"rock and roll": -1.0, "electro": 1.0, "techno": 1.0}
NEUTRAL = When()

# The transitions that come up by themselves, with their first place. The others only play when a scene or a person names them.
TRANSITIONS: Dict[str, When] = {name: spec.when for name, spec in CATALOG.items() if spec.when is not None and name == spec.name}
USUAL: Dict[str, float] = {WALK: 4.0}       # times the chance of another one: it only plays on a steady groove


def chances(places: Mapping[str, When], style: str, moment: int) -> Dict[str, float]:
    """What this music multiplies the chance of each one by, among these."""
    sign, found = SIGN.get(style, 0.0), {}
    for name, when in places.items():
        lean = when.style if when.techno is None or style != "techno" else when.techno
        found[name] = math.exp(STRENGTH * (sign * lean + moment * when.moment))
    return _limited(found)


def _limited(found: Dict[str, float]) -> Dict[str, float]:
    """Bring down those that would take more than the largest share."""
    largest, rest = max(LARGEST_SHARE, FEW / max(1, len(found))), dict(found)
    while rest:
        limit = largest * sum(rest.values()) / (1.0 - (len(found) - len(rest)) * largest)
        above = [name for name, factor in rest.items() if factor > limit]
        if not above:
            return {name: min(factor, limit) for name, factor in found.items()}
        for name in above:
            del rest[name]
    return found


class WhenItComesUp:
    """The places on the map, and the music heard now."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.heard: str = ""
        self.moment: int = 0
        self.effects: Dict[str, When] = {}
        self.transitions: Dict[str, When] = dict(TRANSITIONS)

    def listen(self, music: MusicSnapshot) -> None:
        self.heard, self.moment = music.style, music.moment

    @property
    def state(self) -> str:
        """"on", or why the style does not count: "off", "no_effect"."""
        if not self.enabled:
            return "off"
        known = self.heard in SIGN and any(w.style or w.techno for w in self.effects.values())
        return "on" if known else "no_effect"

    def log_weights(self, modes: Iterable[str]) -> Dict[str, float]:
        """{mode: log of its factor}, empty when the music does not count."""
        if not self.enabled or not (self.moment or self.state == "on"):
            return {}
        places = {name: self.effects.get(name, NEUTRAL) for name in modes}
        return {name: math.log(factor) for name, factor in chances(places, self.heard, self.moment).items()}

    def transition_weights(self, names: Sequence[str]) -> List[float]:
        style, moment = (self.heard, self.moment) if self.enabled else ("", 0)
        found = self.shares({name: self.transitions.get(name, NEUTRAL) for name in names}, style, moment)
        return [found[name] for name in names]

    @staticmethod
    def shares(places: Mapping[str, When], style: str, moment: int) -> Dict[str, float]:
        """How the transitions share the changes, when all of them may play."""
        found = {name: USUAL.get(name, 1.0) * factor for name, factor in chances(places, style, moment).items()}
        return {name: weight / sum(found.values()) for name, weight in found.items()}


def factors(log_weights: Dict[str, float], modes: Iterable[Optional[str]]) -> Tuple[Tuple[str, float], ...]:
    """((mode, factor), ...), each mode once: why these modes were drawn."""
    return tuple((m, round(math.exp(log_weights.get(m, 0.0)), 2)) for m in dict.fromkeys(modes))
