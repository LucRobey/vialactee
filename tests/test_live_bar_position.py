"""
tests/test_live_bar_position.py
music/LiveBarPosition.py: `bar_position` when the sound is live. Scripted like tests/test_bar_position_signal.py, but the
sound of a beat arrives after the beat is played, as with music/LiveBeatPlanner.py.
"""
import tracemalloc

import numpy as np
import pytest

from music.BarPositionSignal import BarPositionSignal
from music.LiveBarPosition import KNOWN_AFTER, LiveBarPosition, make_bar_position
from music.MusicSignals import MusicSignals
from tests.test_bar_position_signal import EVERY, FPS, NOTES, _inputs

LATE = 9            # ticks between a beat played and its sound


def play(ticks, bar=None, start=0, shift=0, beats=True):
    """The number shown at each beat, and the music's own. `shift`: beats by which the song starts elsewhere in its bar."""
    if bar is None:
        bar = LiveBarPosition(0.0)
        bar.lead = LATE / FPS
    signals, shown = MusicSignals(), []
    for k in range(start, start + ticks):
        sound = max(0, k - LATE) + shift * EVERY
        rises, levels = _inputs(sound)
        beat = beats and k % EVERY == 0
        bar.update(k / FPS, 1 / FPS, rises, levels, beat, (k % EVERY) / EVERY, 120.0, signals, NOTES[(sound // EVERY // 4) % 2])
        if beat:
            shown.append((signals.bar_position, (k // EVERY + shift) % 4 + 1))
    return shown, bar, signals


def test_the_count_for_each_look_ahead():
    assert type(make_bar_position(0.0)) is LiveBarPosition and type(make_bar_position(5.0)) is BarPositionSignal


@pytest.mark.parametrize("shift", range(4))
def test_finds_the_place_in_the_bar_from_past_sound_only(shift):
    shown, _, _ = play(30 * FPS, shift=shift)
    assert all(number == real for number, real in shown[24:])


def test_not_known_before_enough_beats_are_heard():
    shown, _, _ = play(30 * FPS)
    numbers = [number for number, _ in shown]
    assert numbers[:KNOWN_AFTER] == [0] * KNOWN_AFTER and 0 not in numbers[KNOWN_AFTER + 4:]


def test_finds_a_new_song_that_starts_elsewhere_in_its_bar():
    _, bar, _ = play(40 * FPS)
    shown, _, _ = play(40 * FPS, bar=bar, start=40 * FPS, shift=1)
    assert all(number == real for number, real in shown[40:])


def test_the_count_starts_again_after_a_silence():
    _, bar, _ = play(20 * FPS)
    _, bar, signals = play(4 * FPS, bar=bar, start=20 * FPS, beats=False)
    shown, _, _ = play(2 * FPS, bar=bar, start=24 * FPS)
    assert [number for number, _ in shown] == [0] * 4


def test_a_missed_beat_moves_the_count_by_two():
    _, bar, _ = play(30 * FPS)
    play(EVERY, bar=bar, start=30 * FPS, beats=False)
    shown, _, _ = play(4 * EVERY, bar=bar, start=30 * FPS + EVERY)
    assert all(number == real for number, real in shown)


def test_a_tick_keeps_no_memory():
    _, bar, _ = play(20 * FPS)
    tracemalloc.start()
    before = tracemalloc.get_traced_memory()[0]
    play(10 * FPS, bar=bar, start=20 * FPS)
    grown = tracemalloc.get_traced_memory()[0] - before
    tracemalloc.stop()
    assert grown < 20_000 and isinstance(bar._S, np.ndarray)
