"""Sends the light to the controller, in Art-Net 4.

Art-Net(TM) Designed by and Copyright Artistic Licence Holdings Ltd
"""
import socket
import sys

from light_guard.answers import ControllerAnswers

PORT = 6454
CHANNELS_PER_UNIVERSE = 512
BIGGEST_UNIVERSE = 32767
CLEAR_PICTURES = 3          # more than one, because a message can be lost
# Name, message type 0x5000 (low byte first), protocol 14 (high byte first).
DMX_START = b"Art-Net\x00" + b"\x00\x50" + b"\x00\x0e"
SYNC_MESSAGE = b"Art-Net\x00" + b"\x00\x52" + b"\x00\x0e" + b"\x00\x00"


def patch(strips, first_universe, bytes_per_lamp=3):
    """Which bytes go to which universe: a list of (universe, start, end).

    `strips` is the number of lamps on each output of the controller. Each
    output starts its own universe, and a lamp is never cut between two.
    `first_universe` is one number, and the outputs follow each other, or a
    list with the first universe of each output.
    """
    firsts = first_universe if isinstance(first_universe, (list, tuple)) else None
    if firsts is not None and len(firsts) < len(strips):
        raise ValueError("Every output needs its first universe")
    bytes_per_universe = CHANNELS_PER_UNIVERSE // bytes_per_lamp * bytes_per_lamp
    addresses = []
    universe = first_universe
    strip_start = 0
    for output, lamps in enumerate(strips):
        if firsts is not None:
            universe = firsts[output]
        strip_end = strip_start + lamps * bytes_per_lamp
        for start in range(strip_start, strip_end, bytes_per_universe):
            addresses.append((universe, start, min(start + bytes_per_universe, strip_end)))
            universe += 1
        strip_start = strip_end
    numbers = [address[0] for address in addresses]
    if len(set(numbers)) < len(numbers):
        raise ValueError("Two outputs use the same universe")
    if numbers and (min(numbers) < 0 or max(numbers) > BIGGEST_UNIVERSE):
        raise ValueError(f"Universes must be between 0 and {BIGGEST_UNIVERSE}")
    return addresses


def dmx_message(universe, sequence, values):
    if len(values) % 2:         # the length must be even
        values += b"\x00"
    return (DMX_START + bytes([sequence, 0]) + universe.to_bytes(2, "little")
            + len(values).to_bytes(2, "big") + values)


def own_address_towards(controller_ip):
    """The address of the network card that leads to the controller."""
    if controller_ip.startswith("127."):
        return "127.0.0.1"
    # Connecting a UDP socket sends nothing: it only picks our address.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect((controller_ip, PORT))
        return probe.getsockname()[0]


def open_socket(send_from):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        if sys.platform != "win32":
            # Lets the fake controller use the same port on another address.
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # For ArtSync and for the search, which go to every machine.
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.bind((send_from, PORT))
        sock.setblocking(False)
    except OSError:
        sock.close()
        raise
    return sock


class Sender:
    def __init__(self, controller_ip, send_from, addresses, sync_to=None, before=None):
        """`sync_to` is the address that gets ArtSync after each picture, or None.

        `before` is the sender in use until now: only one can have the port, so its
        socket is used again when it is on the same network card.
        """
        self.problem = None         # why the last sending failed
        self._controller = (controller_ip, PORT)
        self._addresses = addresses
        self._sync = (sync_to, PORT) if sync_to else None
        # Goes on from the last one: a controller may drop a number that seems late.
        self._sequence = before._sequence if before else 0
        self._clearing = 0          # pictures that still have to clear old lamps
        self._left = []             # universes that are not used any more
        self.send_from = send_from
        same_card = before is not None and before.send_from == send_from
        self.sock = before.sock if same_card else open_socket(send_from)
        if same_card and before.controller_ip == controller_ip:
            self.answers = before.answers
        else:
            self.answers = ControllerAnswers(self.sock, self._controller)

    @property
    def controller_ip(self):
        return self._controller[0]

    def clear_after(self, addresses):
        """A controller keeps what it got. Lamps that nobody sends to must go dark."""
        used = {address[0] for address in self._addresses}
        self._left = [address[0] for address in addresses if address[0] not in used]
        self._clearing = CLEAR_PICTURES

    def go_dark(self):
        for _ in range(CLEAR_PICTURES):
            self.send(bytes(self._addresses[-1][2]))

    def send(self, light):
        self._sequence = self._sequence % 255 + 1       # 0 means "not used"
        self.problem = None
        for universe, start, end in self._addresses:
            values = light[start:end]
            if self._clearing:
                values = values.ljust(CHANNELS_PER_UNIVERSE, b"\x00")
            self._send(dmx_message(universe, self._sequence, values), self._controller)
        if self._clearing:
            self._clearing -= 1
            for universe in self._left:
                self._send(dmx_message(universe, self._sequence,
                                       bytes(CHANNELS_PER_UNIVERSE)), self._controller)
        if self._sync:
            self._send(SYNC_MESSAGE, self._sync)

    def _send(self, message, address):
        try:
            self.sock.sendto(message, address)
        except OSError as error:        # a cable was pulled: keep trying
            self.problem = str(error)

    def close(self):
        self.sock.close()
