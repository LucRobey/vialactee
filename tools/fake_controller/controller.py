"""The fake controller itself: what a real one does with each message."""
import base64
import random
import threading
from collections import deque

import numpy as np

import artnet_rules as rules
from flash_counter import FlashCounter, flashes_of_share

SYNC_TIMEOUT_S = 4.0       # from the specification
SECOND_SENDER_S = 10.0     # from the specification (its merge time-out)
POLL_REPLY_MAX_DELAY_S = 1.0
RESEND_S = 1.0             # the specification advises 0.8 to 1.0 s
RESEND_MARGIN_S = 0.1      # a computer never sends at the exact moment
LATE_MESSAGES = 20         # this far behind is "late", further is a jump ahead
FLASH_LIMIT = 3            # WCAG: no more than three in any second


class Universe:
    def __init__(self, number):
        self.number = number
        self.shown = b""
        self.waiting = None        # received, but not shown before ArtSync
        self.new_since_sync = False
        self.sender = None
        self.last_time = None
        self.sequence = 0
        self.accepted = 0
        self.longest_silence = 0.0
        self.silence_noted = False
        self.arrivals = deque()
        self.rate_noted_at = None
        self.flashes = None


class Controller:
    """Thread-safe. Times are seconds from any steady clock."""

    def __init__(self, universes, channels=3, ip="127.0.0.2", max_rate=44,
                 flash_share=0.25, on_accept=None, reply_delay=None):
        self.channels = channels
        self.ip = ip
        self.max_rate = max_rate
        self.flash_share = flash_share
        self.can_see_broadcast = None
        self._on_accept = on_accept
        self._reply_delay = reply_delay or (
            lambda: random.uniform(0, POLL_REPLY_MAX_DELAY_S))
        self._universes = {n: Universe(n) for n in sorted(universes)}
        self._lock = threading.RLock()
        self._sync_mode = False
        self._last_sync = None
        self._last_dmx_sender = None
        self._replies = []
        self._reply_count = 0
        self._clear_counts()

    # ---- what comes in -------------------------------------------------

    def receive(self, data, sender_ip, sender_port, now, broadcast=None):
        """Handle one message. Returns "accepted", "refused" or "ignored"."""
        with self._lock:
            self._tick(now)
            try:
                message = rules.read_message(data, broadcast)
                if isinstance(message, rules.Other):
                    self._ignored += 1
                    return "ignored"
                if isinstance(message, rules.Dmx):
                    self._dmx(message, sender_ip, now)
                elif isinstance(message, rules.Sync):
                    self._sync(sender_ip, now)
                else:
                    self._poll(message, sender_ip, now)
            except rules.Refused as why:
                self._refused += 1
                self._note(self._refusals, str(why), now)
                return "refused"
            self._accepted += 1
            if sender_port != rules.ART_NET_PORT:
                self._remark(f"Sent from port {sender_port}, not 6454", now)
            return "accepted"

    def _dmx(self, message, sender_ip, now):
        universe = self._universes.get(message.universe)
        if universe is None:
            raise rules.Refused(f"Universe {message.universe} is not one of mine")
        quiet = None if universe.last_time is None else now - universe.last_time
        if (universe.sender not in (None, sender_ip)
                and quiet < SECOND_SENDER_S):
            # A real controller would mix the two pictures (HTP). Only one
            # program may send to the lamps, so here it is a mistake.
            raise rules.Refused("A second sender is using the same universe")
        self._check_sequence(universe, message.sequence, quiet, now)

        for remark in message.remarks:
            self._remark(remark, now)
        universe.sender = self._last_dmx_sender = sender_ip
        universe.sequence = message.sequence
        universe.last_time = now
        universe.silence_noted = False
        universe.accepted += 1
        universe.new_since_sync = True
        self._check_rate(universe, now)
        if self._on_accept:
            self._on_accept(now, message)

        if self._sync_mode:
            if universe.waiting is not None:
                self._remark(f"Universe {universe.number} was sent twice "
                             "before ArtSync", now)
            universe.waiting = message.values
        else:
            self._show(universe, message.values, now)

    def _check_sequence(self, universe, sequence, quiet, now):
        # Sequence 0 means "not used". After a silence, the sender may have
        # restarted, so any number is a good start.
        if not sequence or not universe.sequence or quiet > RESEND_S:
            return
        step = (sequence - universe.sequence) % 255
        if step == 0:
            raise rules.Refused("Same sequence number twice")
        if step > 255 - LATE_MESSAGES:
            raise rules.Refused("Late message: a newer one was already received")
        if step > 1:
            self._lost += step - 1
            self._remark(f"Messages lost on universe {universe.number}", now)

    def _check_rate(self, universe, now):
        universe.arrivals.append(now)
        while universe.arrivals[0] <= now - 1:
            universe.arrivals.popleft()
        noted = universe.rate_noted_at
        # Two more than allowed: arrival times are never perfectly regular.
        if (len(universe.arrivals) > self.max_rate + 2
                and (noted is None or now - noted >= 1)):
            universe.rate_noted_at = now
            self._remark(f"More than {self.max_rate} pictures per second", now)

    def _sync(self, sender_ip, now):
        if self._last_dmx_sender != sender_ip:
            raise rules.Refused("ArtSync does not come from the sender of the pictures")
        missing = [str(u.number) for u in self._universes.values()
                   if not u.new_since_sync]
        if missing:
            self._torn += 1
            self._remark("ArtSync before the picture was complete: missing "
                         f"universe {', '.join(missing)}", now)
        self._sync_mode = True
        self._last_sync = now
        self._show_waiting(now)
        self._pictures += 1

    def _poll(self, message, sender_ip, now):
        mine = list(self._universes)
        if message.target:
            low, high = message.target
            if not any(low <= number <= high for number in mine):
                return
        self._reply_count += 1
        when = now + self._reply_delay()
        for reply in rules.poll_replies(self.ip, mine, self.max_rate,
                                        self._reply_count):
            self._replies.append((when, reply, sender_ip))

    # ---- what goes out -------------------------------------------------

    def _show_waiting(self, now):
        for universe in self._universes.values():
            universe.new_since_sync = False
            if universe.waiting is not None:
                self._show(universe, universe.waiting, now)
                universe.waiting = None

    def _show(self, universe, values, now):
        # A shorter message leaves the lamps after it as they were.
        universe.shown = values + universe.shown[len(values):]
        lamps = len(universe.shown) // self.channels
        if not lamps:
            return
        if universe.flashes is None or universe.flashes.lamps != lamps:
            universe.flashes = FlashCounter(lamps, self.channels)
        universe.flashes.show(
            np.frombuffer(universe.shown, np.uint8, lamps * self.channels), now)
        most_lamps, busiest = self._count_flashes(now)
        self._most_flashes = max(self._most_flashes, most_lamps)
        self._most_busiest = max(self._most_busiest, busiest)
        too_many = most_lamps > FLASH_LIMIT
        if too_many and not self._over_limit:
            self._remark("More than 3 flashes in one second", now)
        self._over_limit = too_many

    def _count_flashes(self, now):
        counts = [u.flashes.per_lamp(now) for u in self._universes.values()
                  if u.flashes]
        if not counts:
            return 0, 0
        counts = np.concatenate(counts)
        return flashes_of_share(counts, self.flash_share), int(counts.max())

    def due_replies(self, now):
        """ArtPollReply messages to send now, as (bytes, ip address)."""
        with self._lock:
            due = [r for r in self._replies if r[0] <= now]
            self._replies = [r for r in self._replies if r[0] > now]
            return [(reply, ip) for _, reply, ip in due]

    # ---- time passing --------------------------------------------------

    def tick(self, now):
        with self._lock:
            self._tick(now)

    def _tick(self, now):
        if self._sync_mode and now - self._last_sync >= SYNC_TIMEOUT_S:
            self._sync_mode = False
            self._show_waiting(now)
            self._remark("ArtSync stopped for 4 seconds", now)
        for universe in self._universes.values():
            if universe.last_time is None:
                continue
            silence = now - max(universe.last_time, self._counting_since or 0)
            universe.longest_silence = max(universe.longest_silence, silence)
            if (silence > RESEND_S + RESEND_MARGIN_S
                    and not universe.silence_noted):
                universe.silence_noted = True
                self._remark(f"Universe {universe.number} was silent for more "
                             "than 1 second", now)

    # ---- counts ---------------------------------------------------------

    def _clear_counts(self, now=None):
        self._counting_since = now
        self._accepted = self._refused = self._ignored = 0
        self._remark_count = self._lost = self._torn = self._pictures = 0
        self._refusals = {}
        self._remarks = {}
        self._most_flashes = self._most_busiest = 0
        self._over_limit = False
        for universe in self._universes.values():
            universe.accepted = 0
            universe.longest_silence = 0.0
            universe.silence_noted = False
            universe.flashes = None

    def start_again(self, now):
        """Put every count back to zero. The lamps stay as they are."""
        with self._lock:
            self._clear_counts(now)

    def _remark(self, text, now):
        self._remark_count += 1
        self._note(self._remarks, text, now)

    @staticmethod
    def _note(notes, text, now):
        count = notes[text][0] if text in notes else 0
        notes[text] = (count + 1, now)

    def state(self, now):
        """Everything the screen shows, ready for JSON."""
        with self._lock:
            self._tick(now)
            flashes, busiest = self._count_flashes(now)
            return {
                "accepted": self._accepted,
                "refused": self._refused,
                "remarks": self._remark_count,
                "ignored": self._ignored,
                "lost": self._lost,
                "pictures": self._pictures,
                "torn": self._torn,
                "sync": self._sync_mode,
                "can_see_broadcast": self.can_see_broadcast,
                "channels": self.channels,
                "flashes": flashes,
                "most_flashes": self._most_flashes,
                "busiest_lamp": busiest,
                "most_busiest_lamp": self._most_busiest,
                "flash_limit": FLASH_LIMIT,
                "refusals": self._list(self._refusals, now),
                "remark_list": self._list(self._remarks, now),
                "universes": [{
                    "number": u.number,
                    "accepted": u.accepted,
                    "sender": u.sender,
                    "silence": None if u.last_time is None
                    else round(now - u.last_time, 2),
                    "longest_silence": round(u.longest_silence, 2),
                    "shown": base64.b64encode(u.shown).decode(),
                } for u in self._universes.values()],
            }

    @staticmethod
    def _list(notes, now):
        newest_first = sorted(notes.items(), key=lambda n: -n[1][1])
        return [{"text": text, "count": count, "ago": round(now - at, 1)}
                for text, (count, at) in newest_first]
