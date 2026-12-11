"""Advent Calendar: 24 windows around the room. They open one by one up to today's date, and today's window sparkles.
From the 24th on, all of them are open and the whole room celebrates. Outside December, all 24 open too.

Lead: level (speed). A Christmas mode (theme "christmas" in config/modes.json).
"""
import datetime

from modes.Christmas_mode_base import GOLD, GREEN, ICE, MAGENTA, RED, WHITE, ChristmasMode, ease, math, np

WINDOWS = {"v1": 4, "v2": 4, "v3": 4, "v4": 4, "h00": 2, "h20": 1, "h30": 1, "h11": 1, "h10": 1, "h32": 1, "h31": 1}   # 24 in all
# the number of each window, in the order of WINDOWS: scattered, as on a real calendar
NUMBERS = (7, 18, 3, 22, 14, 1, 20, 9, 11, 5, 24, 16, 2, 19, 8, 13, 23, 4, 15, 6, 21, 10, 17, 12)
OPEN_EVERY_S, HOLD_S, CLOSE_S = 0.5, 10.0, 1.5
COLORS = (RED, GOLD, GREEN, MAGENTA)


def today_number() -> int:
    day = datetime.date.today()
    return min(24, day.day) if day.month == 12 else 24


class Advent_calendar_mode(ChristmasMode):
    """Advent Calendar. Lead: level (speed)."""

    def bound(self) -> None:
        first = 0
        for seg, count in WINDOWS.items():
            if seg == self.seg:
                break
            first += count
        count = WINDOWS.get(self.seg, 1)
        self.windows = []                                  # (number, first LED, last LED)
        for k in range(count):
            lo, hi = self.n * k / count + 3.0, self.n * (k + 1) / count - 4.0
            self.windows.append((NUMBERS[(first + k) % 24], lo, hi))

    def reset(self) -> None:
        self.today = today_number()

    def paint(self) -> None:
        opening = OPEN_EVERY_S * self.today
        now = self.t % (opening + HOLD_S + CLOSE_S)
        closing = ease((now - opening - HOLD_S) / CLOSE_S)
        for number, lo, hi in self.windows:
            age = now - OPEN_EVERY_S * (number - 1)
            mid, half = 0.5 * (lo + hi), 0.5 * (hi - lo)
            self.blob(self.i, lo, 1.0, ICE, 0.6)           # the frame
            self.blob(self.i, hi, 1.0, ICE, 0.6)
            if number > self.today or age <= 0.0:
                continue
            candle = 0.85 + 0.15 * math.sin(self.t * 3.0 + number * 2.4)
            wide = (half - 4.0) * ease(age * 2.5) * (1.0 - closing)
            if wide < 0.5:
                continue
            self.blob(self.i, mid, wide, COLORS[number % 4], candle)
            if number == self.today or self.today == 24:   # sparkles inside today's window
                np.add(self.noise, self.t * 0.8, out=self.g)
                np.mod(self.g, 1.0, out=self.g)
                np.subtract(self.g, 0.7, out=self.g)
                np.multiply(self.g, 5.0, out=self.g)
                np.clip(self.g, 0.0, 1.0, out=self.g)
                np.subtract(self.i, mid, out=self._inv[:, 0])
                np.abs(self._inv, out=self._inv)
                np.less_equal(self._inv, wide, out=self._inv)
                np.multiply(self.g, self._inv[:, 0], out=self.g)
                self.over(WHITE)
