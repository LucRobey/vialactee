"""Sends the light to the controller, in Art-Net 4.

Art-Net(TM) Designed by and Copyright Artistic Licence Holdings Ltd
"""
import socket
import sys

from light_guard.answers import ControllerAnswers

PORT = 6454
CHANNELS_PER_UNIVERSE = 512
BIGGEST_UNIVERSE = 32767
# Name, message type 0x5000 (low byte first), protocol 14 (high byte first).
DMX_START = b"Art-Net\x00" + b"\x00\x50" + b"\x00\x0e"
SYNC_MESSAGE = b"Art-Net\x00" + b"\x00\x52" + b"\x00\x0e" + b"\x00\x00"


def patch(strips, first_universe, bytes_per_lamp=3):
    """Which bytes go to which universe: a list of (universe, start, end).

    `strips` is the number of lamps on each output of the controller. Each
    output starts its own universe, and a lamp is never cut between two.
    """
    bytes_per_universe = CHANNELS_PER_UNIVERSE // bytes_per_lamp * bytes_per_lamp
    addresses = []
    universe = first_universe
    strip_start = 0
    for lamps in strips:
        strip_end = strip_start + lamps * bytes_per_lamp
        for start in range(strip_start, strip_end, bytes_per_universe):
            addresses.append((universe, start, min(start + bytes_per_universe, strip_end)))
            universe += 1
        strip_start = strip_end
    if first_universe < 0 or universe - 1 > BIGGEST_UNIVERSE:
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


class Sender:
    def __init__(self, controller_ip, send_from, addresses, sync_to=None):
        """`sync_to` is the address that gets ArtSync after each picture, or None."""
        self.problem = None         # why the last sending failed
        self._controller = (controller_ip, PORT)
        self._addresses = addresses
        self._sync = (sync_to, PORT) if sync_to else None
        self._sequence = 0
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        if sys.platform != "win32":
            # Lets the fake controller use the same port on another address.
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if sync_to:             # it is usually the address of every machine
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self._sock.bind((send_from, PORT))
        self._sock.setblocking(False)
        self.answers = ControllerAnswers(self._sock, self._controller)

    def send(self, light):
        self._sequence = self._sequence % 255 + 1       # 0 means "not used"
        self.problem = None
        for universe, start, end in self._addresses:
            self._send(dmx_message(universe, self._sequence, light[start:end]),
                       self._controller)
        if self._sync:
            self._send(SYNC_MESSAGE, self._sync)

    def _send(self, message, address):
        try:
            self._sock.sendto(message, address)
        except OSError as error:        # a cable was pulled: keep trying
            self.problem = str(error)

    def close(self):
        self._sock.close()
