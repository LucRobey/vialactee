"""Change One Thing (modes/Change_one_thing_mode.py): one thing changes every four bars, all three after a long break."""
import types

import numpy as np

from modes.Change_one_thing_mode import COLOUR, MOVEMENT, PLACE, Change_one_thing_mode
from tools.choreography_matrix import SyntheticListener

DT = 1 / 30
STRIPS = ("v1", "h00", "h10")


def play(beats, kick=lambda beat: True):
    """120 beats a minute on three strips. Returns what the room shows after each beat, as (place, colour, movement)."""
    listener = SyntheticListener()
    listener.dt = DT
    modes = [Change_one_thing_mode("c", s, listener, None, list(range(40)), np.zeros((40, 3), dtype=np.int32), {}) for s in STRIPS]
    shown = []
    for f in range(beats * 15):
        on = f % 15 == 0
        played = kick(f // 15)
        listener.signals = types.SimpleNamespace(beat=1.0 if on else 0.0, kick=0.9 if on and played else 0.0, kick_present=played,
                                                 breakdown=not played, no_beat=False)
        for mode in modes:
            mode.run()
        assert len({id(m.story) for m in modes}) == 1
        if f % 15 == 14:
            shown.append(tuple(modes[0].story.now))
    return shown


def test_one_thing_at_a_time_every_sixteen_beats_and_once_for_all_strips():
    shown = play(70)
    changes = [(i, [k for k in range(3) if a[k] != b[k]]) for i, (a, b) in enumerate(zip(shown, shown[1:]), 1)]
    changes = [(i, what) for i, what in changes if what]
    assert [what for _, what in changes] == [[COLOUR], [MOVEMENT], [PLACE], [COLOUR]]
    assert [b - a for (a, _), (b, _) in zip(changes, changes[1:])] == [16, 16, 16]


def test_nothing_changes_while_the_kick_is_away_and_all_three_when_it_returns():
    shown = play(46, kick=lambda beat: beat < 10 or beat >= 40)
    assert set(shown[:40]) == {(0, 0, 0)}
    assert shown[-1] == (1, 1, 1)
