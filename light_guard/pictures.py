"""How the app hands its pictures to Light Guard, on this computer only.

A picture is the colour of every lamp at one moment. It is too big for one
message, so it travels in parts and is only used when every part has arrived.
"""
import struct

GUARD_ADDRESS = ("127.0.0.1", 9010)
HEADER = struct.Struct("<4sIIHHH")   # name, run of the app, picture, part, parts, lamps
NAME = b"VLG1"
LAMPS_PER_PART = 390                 # keeps a message under the 1,202 bytes of AXIOM-04
BYTES_PER_PART = LAMPS_PER_PART * 3
BIGGEST_MESSAGE = 2048


def parts_needed(lamps):
    return -(-lamps // LAMPS_PER_PART)


def pack(run, number, colours):
    """The messages that carry one picture. `colours` is R, G, B for each lamp."""
    lamps = len(colours) // 3
    parts = parts_needed(lamps)
    for part in range(parts):
        start = part * BYTES_PER_PART
        yield (HEADER.pack(NAME, run, number, part, parts, lamps)
               + colours[start:start + BYTES_PER_PART])


class PictureReader:
    """Puts the parts back together and listens to one app at a time."""

    def __init__(self, lamps, app_gone_s):
        self.lamps = lamps
        self.wrong_size = None       # lamps of an app made for another chandelier
        self.second_app_time = float("-inf")    # when another app last tried to play
        self._app_gone_s = app_gone_s
        self._run = None
        self._number = -1
        self._parts = {}
        self._last_complete = None

    def change_lamps(self, lamps):
        """Another chandelier: the app that plays now, made for the old one, is not heard any more."""
        self.lamps = lamps
        self.wrong_size = None
        self._number, self._parts, self._last_complete = -1, {}, None

    def app_is_gone(self):
        """Its place is free at once, for the next one."""
        self._last_complete = None

    def read(self, message, now):
        """The colours of a complete picture, or None."""
        if len(message) < HEADER.size:
            return None
        name, run, number, part, parts, lamps = HEADER.unpack_from(message)
        if name != NAME:
            return None
        if lamps != self.lamps:
            self.wrong_size = lamps
            return None
        colours = message[HEADER.size:]
        expected = min(BYTES_PER_PART, lamps * 3 - part * BYTES_PER_PART)
        if parts != parts_needed(lamps) or len(colours) != expected:
            return None

        if run != self._run:
            playing = (self._last_complete is not None
                       and now - self._last_complete < self._app_gone_s)
            if playing:
                self.second_app_time = now
                return None
            self._run, self._number, self._parts = run, -1, {}
        if number < self._number:
            return None
        if number > self._number:
            self._number, self._parts = number, {}
        self._parts[part] = colours
        if len(self._parts) < parts:
            return None
        picture = b"".join(self._parts[i] for i in range(parts))
        self._number, self._parts = number + 1, {}
        self._last_complete = now
        self.wrong_size = None
        return picture
