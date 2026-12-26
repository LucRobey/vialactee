"""At most 3 flashes in any second, on the whole picture. The last step before the lamps.

A flash is a rise of the light and a fall, or a fall and a rise. Two things are followed,
for red, green and blue each on its own:

- The whole picture (the average of all the lamps): never more than 3.
- Each lamp: when more than a fifth of the lamps would pass 3 together, none of them may.
  Fewer lamps may, so a light that runs along the strips is not touched.

When the 3 are used up, the next rise is held back until a second has passed. A fall is
always allowed: so Blackout is never late, and since this step only takes light away, it
cannot make a flash of its own.

Two counts run side by side, because a change is not noted at the same moment with another
threshold. One is exactly the public rule, WCAG 2, on the values sent. The other follows the
brightness in use, because a dimmed strobe is still a strobe in a dark room. Time and share
of lamps are a little stricter than the rule: a real controller gets the pictures a few
milliseconds early or late, and must never count a fourth.
"""
import numpy as np

FLASHES = 3
RULE_CHANGE = 25.5          # WCAG: 10% of the brightest value
RULE_BRIGHT = 204.0         # WCAG: a change that stays above 80% does not count
SMALLEST_CHANGE = 0.08      # in the second count: share of the brightness in use
SMALLEST_BYTES = 3.0        # below, it is only the rounding of the colours
WINDOW_S = 1.05
LAMPS_SHARE = 0.20          # WCAG says 0.25
# A rise needs room for itself and for the fall that will follow: 2 changes make a flash.
CHANGES_BEFORE_RISE = 2 * FLASHES - 1


class Changes:
    """How often many values changed direction during the last second.

    A run is all that goes the same way: a rise, until the next fall. A run counts as long as
    it moved during the last second, even if it began earlier: who looks from now on sees it.
    `smallest` is the change that counts, `bright` the level above which none does.
    """

    def __init__(self, count, smallest, bright=float("inf")):
        self.smallest = smallest
        self.number = np.zeros(count, np.int32)
        self._bright = bright
        self._direction = np.zeros(count, np.int8)
        self._low = None        # since the last move that counted
        self._high = None
        # When the latest runs moved last. More than enough of them to know 3 flashes.
        self._moved = np.full((4 * FLASHES, count), -np.inf)
        self._newest = np.zeros(count, np.intp)
        self._all = np.arange(count)

    def change_values(self, places):
        """Other values from now on. `places` says where each was before, or -1 for a new
        one, which was dark. What was already counted is not forgotten."""
        new = places < 0

        def moved(old, fresh):
            return np.where(new, np.array(fresh, old.dtype), old[..., places])

        self.number = moved(self.number, 0)
        self._direction = moved(self._direction, 0)
        self._moved = moved(self._moved, -np.inf)
        self._newest = moved(self._newest, 0)
        self._all = np.arange(len(places))
        if self._low is not None:
            self._low = moved(self._low, 0)
            self._high = moved(self._high, 0)

    def forget(self, now):
        self.number = np.count_nonzero(self._moved > now - WINDOW_S, axis=0)

    def would_pass(self, values):
        """Which values rise now although their 3 flashes are used up."""
        if self._low is None:
            return np.zeros(len(self.number), bool)
        return ((self._direction <= 0) & (self.number > CHANGES_BEFORE_RISE)
                & self._rises(values))

    def passed(self):
        """Which values have more than 3 flashes, or will when they fall again."""
        return self.number + (self._direction > 0) > 2 * FLASHES + 1

    def highest_allowed(self):
        """Just under what counts as a rise."""
        return self._low + self.smallest * 0.9

    def note(self, values, now):
        """These values are really shown."""
        if self._low is None:
            self._low = values.copy()
            self._high = values.copy()
            return
        np.minimum(self._low, values, out=self._low)
        np.maximum(self._high, values, out=self._high)
        rises = self._rises(values)
        falls = (values < self._bright) & (self._high - values >= self.smallest)
        rises, falls = (rises & ~(falls & (self._direction > 0)),
                        falls & ~(rises & (self._direction <= 0)))
        turns = (rises & (self._direction <= 0)) | (falls & (self._direction >= 0))
        moves = rises | falls
        if moves.any():
            self._newest[turns] = (self._newest[turns] + 1) % len(self._moved)
            self._direction[rises] = 1
            self._direction[falls] = -1
            self._low[moves] = values[moves]
            self._high[moves] = values[moves]
            self._moved[self._newest[moves], self._all[moves]] = now
            self.forget(now)

    def _rises(self, values):
        return (self._low < self._bright) & (values - self._low >= self.smallest)


class FlashLimit:
    def __init__(self, lamps):
        self._lamps_allowed = int(lamps * LAMPS_SHARE)
        self._each = [Changes(lamps * 3, RULE_CHANGE, RULE_BRIGHT),
                      Changes(lamps * 3, SMALLEST_BYTES)]
        self._whole = [Changes(3, RULE_CHANGE, RULE_BRIGHT), Changes(3, SMALLEST_BYTES)]

    def change_lamps(self, places):
        """The whole picture goes on being counted as if nothing had changed."""
        self._lamps_allowed = int(len(places) * LAMPS_SHARE)
        values = np.where(places < 0, -1, places * 3)[:, None] + np.arange(3)
        values[places < 0] = -1
        for changes in self._each:
            changes.change_values(values.reshape(-1))

    def limit(self, light, now, full):
        """The light that may be shown: `light` (R, G, B of each lamp), or less.

        `full` is the value of a lamp at the brightness in use. The answer has no decimals,
        because what is counted must be exactly what is sent.
        """
        for changes in (*self._each, *self._whole):
            changes.forget(now)
        for changes in (self._each[1], self._whole[1]):
            changes.smallest = max(SMALLEST_BYTES, full * SMALLEST_CHANGE)
        light = np.floor(light)
        # Each step only takes light away, so it cannot undo what the one before did.
        for changes in self._each:
            light = self._limit_lamps(light, changes)
        for changes in self._whole:
            light = _limit_whole(light, changes)
        average = _average(light)
        for changes in self._each:
            changes.note(light, now)
        for changes in self._whole:
            changes.note(average, now)
        return light

    def _limit_lamps(self, light, changes):
        rising = changes.would_pass(light)
        if not rising.any():
            return light
        lamps = rising.reshape(-1, 3).any(axis=1)
        passed = changes.passed().reshape(-1, 3).any(axis=1)
        if np.count_nonzero(lamps | passed) <= self._lamps_allowed:
            return light
        # The whole lamp goes down together, so that it keeps its colour.
        share = np.ones(len(light), np.float32)
        share[rising] = changes.highest_allowed()[rising] / light[rising]
        return np.floor(light * np.repeat(share.reshape(-1, 3).min(axis=1), 3))


def _limit_whole(light, changes):
    average = _average(light)
    rising = changes.would_pass(average)
    if not rising.any():
        return light
    return np.floor(light * (changes.highest_allowed()[rising] / average[rising]).min())


def _average(light):
    return light.reshape(-1, 3).mean(axis=0)
