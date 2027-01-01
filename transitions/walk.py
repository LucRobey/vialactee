"""
transitions/walk.py - `one_strip_per_bar`: the strips pass to the new look one by one, on the first beat of each bar.

A walk around the room: eleven bars later everything has changed. It waits while the kick is away, for WAIT_S at most.
When the bar is not known it counts four beats, and without any beat it takes a step every NO_BEAT_S.
Any other change (a new song, a drop, a request, a Storage Place) takes its place; see LocalTransitionManager.
"""
from typing import Dict, List, Optional, Sequence, Tuple

from transitions.api import MusicSnapshot, SegmentDescriptor
from transitions.stagger import get_segment_altitude_tier, get_segment_bay_column

TECHNIQUE: str = "one_strip_per_bar"
ORDER: Tuple[str, ...] = ("v1", "h10", "h11", "h00", "v2", "h20", "v3", "h31", "h32", "h30", "v4")
WAIT_S: float = 12.0
NO_BEAT_S: float = 3.0
MIN_STEP_S: float = 1.0         # two first beats closer than this are one


class StripWalk:
    """The strips still to change, and the moment of the next one."""

    def __init__(self) -> None:
        self._left: List[Tuple[str, str]] = []          # (segment name, its new mode), next one last
        self._since_step = 0.0
        self._since_beat = 0.0
        self._beats = 0

    @property
    def active(self) -> bool:
        return bool(self._left)

    def cancel(self) -> None:
        self._left = []

    def begin(self, allocation: Dict[str, str], segments: Sequence[SegmentDescriptor]) -> bool:
        """Plan the walk over the strips that change. False when none does."""
        known = {s.name: s for s in segments}

        def place(name: str) -> Tuple[int, int, int]:
            seg = known[name]
            sid = (seg.id or name.split()[-1]).lower()
            return (ORDER.index(sid), 0, 0) if sid in ORDER else (len(ORDER), get_segment_bay_column(seg), get_segment_altitude_tier(seg))

        names = [n for n, mode in allocation.items() if n in known and not known[n].is_blocked and known[n].active_mode != mode]
        self._left = [(n, allocation[n]) for n in sorted(names, key=place, reverse=True)]
        self._since_step, self._since_beat, self._beats = MIN_STEP_S, 0.0, 0
        return self.active

    def step(self, dt: float, music: MusicSnapshot) -> Optional[Tuple[str, str]]:
        """The strip that changes on this frame, with its new mode."""
        if not self._left:
            return None
        self._since_step += dt
        self._since_beat = 0.0 if music.is_beat else self._since_beat + dt
        self._beats += int(music.is_beat)
        if self._since_step < MIN_STEP_S:
            return None
        if self._since_beat > NO_BEAT_S:
            due = self._since_step >= NO_BEAT_S
        elif music.bar_position > 0:
            due = music.is_beat and music.bar_position == 1
        else:
            due = music.is_beat and self._beats >= 4
        if not due or music.is_kick_away and self._since_step < WAIT_S:
            return None
        self._since_step, self._beats = 0.0, 0
        return self._left.pop()
