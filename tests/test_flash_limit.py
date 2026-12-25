"""Light Guard never shows more than 3 flashes in a second. The fake controller counts.

All the effects on 20 songs are in tools/flash_trial.py.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

from light_guard.__main__ import press
from light_guard.flash_limit import FlashLimit
from light_guard.light import Light

FOLDER = str(Path(__file__).resolve().parents[1] / "tools" / "fake_controller")
sys.path.insert(0, FOLDER)
try:
    from flash_counter import FlashCounter, flashes_of_share
finally:
    sys.path.remove(FOLDER)

LAMPS = 100
RATE = 40


class Watcher:
    """Plays pictures through Light Guard and counts on what comes out."""

    def __init__(self, brightness=100, late=0.0):
        self.light = Light(LAMPS, [100, 100, 100], brightness, brightness)
        self.lamps = FlashCounter(LAMPS, 3)
        self.whole = FlashCounter(1, 3)
        self.most_lamps = self.most_whole = 0
        self.shown = []
        self._late = np.random.default_rng(1).uniform(0, late, 100_000)
        self._tick = 0

    def play(self, picture_at, seconds, press_at=None):
        for _ in range(int(seconds * RATE)):
            now = self._tick / RATE
            for key in (press_at or (lambda tick: ""))(self._tick):
                press(key, self.light)
            self.light.new_picture(picture_at(now).astype(np.uint8).tobytes(), now)
            shown = np.frombuffer(self.light.at(now), np.uint8)
            arrival = now + self._late[self._tick]
            self.lamps.show(shown, arrival)
            self.whole.show(shown.reshape(-1, 3).mean(axis=0), arrival)
            self.most_lamps = max(self.most_lamps,
                                  flashes_of_share(self.lamps.per_lamp(arrival), 0.25))
            self.most_whole = max(self.most_whole, int(self.whole.per_lamp(arrival)[0]))
            self.shown.append(shown)
            self._tick += 1
        return self

    def light_after(self, seconds):
        return np.array(self.shown[int(seconds * RATE):])


def every_lamp(*colour):
    return np.tile(np.array(colour, float), LAMPS)


def strobe(per_second, colour=(255, 255, 255), other=(0, 0, 0)):
    return lambda now: every_lamp(*(colour if now * per_second % 1 < 0.5 else other))


def noise(now):
    return np.random.default_rng(int(now * RATE)).integers(0, 256, LAMPS * 3)


def halves(now):
    """The two halves flash 3 times per second each, one after the other."""
    lamps = np.zeros(LAMPS * 3)
    step = int(now * 6 * 2) % 4
    if step in (0, 2):
        lamps[slice(0, LAMPS * 3 // 2) if step == 0 else slice(LAMPS * 3 // 2, None)] = 255
    return lamps


@pytest.mark.parametrize("picture", [
    strobe(4), strobe(5), strobe(8), strobe(15), strobe(20), strobe(6, (0, 0, 255)),
    strobe(6, (255, 0, 0), (0, 0, 255)), strobe(6, (255, 255, 255), (120, 120, 120)),
    noise, halves,
], ids=["4", "5", "8", "15", "20", "blue", "red and blue", "half", "noise", "halves"])
@pytest.mark.parametrize("late", [0.0, 0.02])
def test_never_more_than_three(picture, late):
    watcher = Watcher(late=late).play(picture, 8)
    assert watcher.most_lamps <= 3
    assert watcher.most_whole <= 3
    assert watcher.light_after(4).any()     # limited, not switched off


def test_a_rise_in_two_steps_counts_for_who_looks_later():
    """Dark, half, a long rest, then full and three strobes: the last rise is a fourth flash."""
    def picture(now):
        if now < 3:
            return every_lamp(*[0 if now < 1 else 100] * 3)
        return every_lamp(*[200 if (now - 3) * 5 % 1 < 0.5 else 100] * 3)

    watcher = Watcher().play(picture, 2)
    watcher.lamps = FlashCounter(LAMPS, 3)      # who looks from now on
    watcher.whole = FlashCounter(1, 3)
    watcher.play(picture, 3)
    assert watcher.most_lamps <= 3 and watcher.most_whole <= 3


@pytest.mark.parametrize("per_second", [1, 2, 2.5])
def test_slow_flashes_are_not_touched(per_second):
    picture = strobe(per_second)
    watcher = Watcher().play(picture, 6)
    for tick in range(2 * RATE, 6 * RATE):
        assert np.array_equal(watcher.shown[tick], picture(tick / RATE))


def test_a_light_that_runs_along_the_lamps_is_not_touched():
    def runner(now):
        lamps = np.full((LAMPS, 3), 40.0)
        lamps[int(now * RATE) % 10] = 255       # ten lamps, each 4 times per second
        return lamps.reshape(-1)

    watcher = Watcher().play(runner, 6)
    for tick in range(2 * RATE, 6 * RATE):
        assert np.array_equal(watcher.shown[tick], runner(tick / RATE))


def test_it_only_takes_light_away():
    watcher = Watcher().play(noise, 5)
    for tick in range(2 * RATE, 5 * RATE):
        assert (watcher.shown[tick] <= noise(tick / RATE)).all()


def test_same_flashes_at_low_brightness():
    """10% of the brightness in use counts, not 10% of the most that the lamps can do."""
    watcher = Watcher(brightness=20).play(strobe(8), 6)
    level = watcher.light_after(2).mean(axis=1)
    rises = (np.diff(level) > 5).sum()
    assert 0 < rises <= 3 * 4 + 1


def test_keys_pressed_quickly_cannot_flash():
    steady = lambda now: every_lamp(255, 255, 255)
    for key in "bt":
        watcher = Watcher().play(steady, 2)
        watcher.play(steady, 5, press_at=lambda tick: key if tick % 3 == 0 else "")
        assert watcher.most_lamps <= 3 and watcher.most_whole <= 3


def test_blackout_is_at_once_even_when_the_flashes_are_used_up():
    watcher = Watcher().play(strobe(8), 3)
    press("b", watcher.light)
    assert not np.frombuffer(watcher.light.at(3.0), np.uint8).any()


@pytest.mark.parametrize("seed", range(12))
def test_random_pictures_for_who_starts_to_look_at_any_moment(seed):
    random = np.random.default_rng(seed)
    full = (255, 180, 76)[seed % 3]
    group = random.integers(0, random.integers(1, 5), LAMPS)
    limit = FlashLimit(LAMPS)
    colours = np.zeros((5, 3))
    lookers = []
    for tick in range(300):
        now = tick / RATE
        if random.random() < 0.3:
            colours = np.clip(colours + random.normal(0, 80, colours.shape), 0, full)
        shown = limit.limit(colours[group].reshape(-1).astype(np.float32), now, full)
        if tick % 7 == 0:
            lookers = [*lookers[-7:], (FlashCounter(LAMPS, 3), FlashCounter(1, 3))]
        for lamps, whole in lookers:
            lamps.show(shown, now)
            whole.show(shown.reshape(-1, 3).mean(axis=0), now)
            assert flashes_of_share(lamps.per_lamp(now), 0.25) <= 3
            assert whole.per_lamp(now)[0] <= 3
