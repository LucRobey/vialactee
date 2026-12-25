"""What to send, and when. No clock and no port of its own: `run(now)` sends what is due, `due` says when to come back.

The app tells the instant of the next beat again and again as its guess improves (`beat`). From that:
- one note per beat, ended NOTE_S later;
- if wanted, the MIDI clock: 24 ticks per beat. The ticks never jump: a new tempo or a beat that moved is caught up by
  sending them at most MAX_PULL faster or slower. "Start" is sent on the first beat and "Stop" when the music stops.
"""
NOTE_S = 0.05
MIN_GAP = 0.4               # of a beat: two notes closer than this are one beat guessed twice
PER_BEAT = 24
MAX_PULL = 0.12
CATCH_UP = 24               # ticks over which a difference is caught up
SLOWEST_S, FASTEST_S = 1.6, 0.24
LATE_S = 0.1                # a beat this late is not played any more
TICK, START, STOP = (0xF8,), (0xFA,), (0xFC,)


class Player:
    def __init__(self, port, channel=1, note=60, clock=False):
        self._port = port
        self._on, self._off = (0x8F + channel, note, 127), (0x7F + channel, note, 0)
        self._silence = (0xAF + channel, 123, 0)        # "all notes off"
        self._clock = clock
        self._waiting = {}                              # beats to come: number -> instant
        self._played = (-1, -1e9)                       # number and instant of the last note
        self._end = None                                # when the note that is on ends
        self._told = []                                 # the latest beats told: number, instant
        self._period = None                             # seconds per beat
        self._tick = None                               # instant of the next clock tick, None when stopped
        self._k = 0                                     # its place in the beat, 0 on the beat
        self._send_all_off()                            # what a program that crashed may have left

    def beat(self, number, at):
        """Beat `number` falls at `at`. Told again when the guess changes."""
        if self._told and self._told[-1][0] == number:
            self._told[-1] = (number, at)
        else:
            self._told = self._told[-3:] + [(number, at)]
        gaps = sorted((b - a) / (m - n) for (n, a), (m, b) in zip(self._told, self._told[1:]) if m > n)
        gaps = [g for g in gaps if FASTEST_S <= g <= SLOWEST_S]
        if gaps:                                        # the middle one: a cut between two songs makes one odd gap
            self._period = gaps[len(gaps) // 2]
        if number > self._played[0]:
            self._waiting[number] = at

    def hold(self):
        """No beat for now."""
        self._waiting.clear()

    def stop(self):
        """The music stopped."""
        self.hold()
        self._told.clear()
        if self._tick is not None:
            self._tick = None
            self._port.send(STOP)

    @property
    def due(self):
        times = list(self._waiting.values()) + [t for t in (self._end, self._tick) if t is not None]
        return min(times) if times else None

    def run(self, now):
        if self._end is not None and self._end <= now:
            self._end_note()
        for number in sorted(n for n, t in self._waiting.items() if t <= now):
            at = self._waiting.pop(number)
            if now - at < LATE_S and at - self._played[1] > MIN_GAP * (self._period or FASTEST_S):
                self._end_note()
                self._port.send(self._on)
                self._end = now + NOTE_S
                self._played = (number, at)
                if self._clock and self._tick is None and self._period is not None:
                    self._port.send(START)
                    self._tick, self._k = at, 0
        while self._tick is not None and self._tick <= now:
            self._port.send(TICK)
            self._k = (self._k + 1) % PER_BEAT
            self._tick += self._interval()
            if now - self._tick > LATE_S:               # this program was held up: do not send them all at once
                self._tick = now + self._period / PER_BEAT

    def _interval(self):
        """Seconds to the next tick, so that tick 0 of a beat ends up on the beats told."""
        base = self._period / PER_BEAT
        left = PER_BEAT - self._k if self._k else 0
        ahead = (self._told[-1][1] - (self._tick + base) - left * base) if self._told else 0.0
        error = (ahead + self._period / 2) % self._period - self._period / 2
        pull = MAX_PULL * base
        return base + min(pull, max(-pull, error / CATCH_UP))

    def _end_note(self):
        if self._end is not None:
            self._end = None
            self._port.send(self._off)

    def _send_all_off(self):
        self._port.send(self._off)
        self._port.send(self._silence)

    def close(self):
        """Leaves nothing playing."""
        self.stop()
        self._end = None
        self._send_all_off()
        self._port.close()
