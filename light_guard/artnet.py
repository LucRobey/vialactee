"""Sends the light to the controller, in Art-Net 4.

Art-Net(TM) Designed by and Copyright Artistic Licence Holdings Ltd
"""
import socket
import sys

from light_guard.answers import ControllerAnswers

PORT = 6454
LAMPS_PER_UNIVERSE = 170        # a lamp is never cut between two universes
BYTES_PER_UNIVERSE = LAMPS_PER_UNIVERSE * 3
BIGGEST_UNIVERSE = 32767
# Name, message type 0x5000 (low byte first), protocol 14 (high byte first).
DMX_START = b"Art-Net\x00" + b"\x00\x50" + b"\x00\x0e"


def patch(strips, first_universe):
    """Which bytes go to which universe: a list of (universe, start, end).

    `strips` is the number of lamps on each output of the controller. Each
    output starts its own universe.
    """
    addresses = []
    universe = first_universe
    strip_start = 0
    for lamps in strips:
        strip_end = strip_start + lamps * 3
        for start in range(strip_start, strip_end, BYTES_PER_UNIVERSE):
            addresses.append((universe, start, min(start + BYTES_PER_UNIVERSE, strip_end)))
            universe += 1
        strip_start = strip_end
    if first_universe < 1 or universe - 1 > BIGGEST_UNIVERSE:
        raise ValueError(f"Universes must be between 1 and {BIGGEST_UNIVERSE}")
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


class Sender:
    def __init__(self, controller_ip, send_from, addresses):
        self.problem = None         # why the last sending failed
        self._controller = (controller_ip, PORT)
        self._addresses = addresses
        self._sequence = 0
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        if sys.platform != "win32":
            # Lets the fake controller use the same port on another address.
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((send_from, PORT))
        self._sock.setblocking(False)
        self.answers = ControllerAnswers(self._sock, self._controller)

    def send(self, light):
        self._sequence = self._sequence % 255 + 1       # 0 means "not used"
        problem = None
        for universe, start, end in self._addresses:
            message = dmx_message(universe, self._sequence, light[start:end])
            try:
                self._sock.sendto(message, self._controller)
            except OSError as error:        # a cable was pulled: keep trying
                problem = str(error)
        self.problem = problem

    def close(self):
        self._sock.close()
