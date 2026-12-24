"""Reads one Art-Net message and says whether a controller must accept it.

Written from the official Art-Net 4 specification only
(https://art-net.org.uk/downloads/art-net.pdf), never from our own sender,
so that a mistake in the sender cannot be repeated here.
"""
from dataclasses import dataclass, field

ART_NET_PORT = 6454
ID = b"Art-Net\x00"
PROTOCOL_VERSION = 14

OP_POLL = 0x2000
OP_POLL_REPLY = 0x2100
OP_DMX = 0x5000
OP_SYNC = 0x5200
# Real Art-Net messages that this fake controller has no use for.
OTHER_OPCODES = {
    OP_POLL_REPLY, 0x2300, 0x2400, 0x2700, 0x5100, 0x6000, 0x7000, 0x7100,
    0x8000, 0x8100, 0x8200, 0x8300, 0x8400, 0x9700, 0x9800, 0x9900, 0x9A00,
    0xF000, 0xF100, 0xF200, 0xF300, 0xF400, 0xF500, 0xF600, 0xF700, 0xF800,
    0xF900,
}

DMX_HEADER_SIZE = 18
SYNC_SIZE = 14
POLL_SIZE = 14


class Refused(Exception):
    """The message breaks a rule, so the lamps must not change."""


@dataclass
class Dmx:
    sequence: int
    universe: int
    values: bytes
    remarks: list = field(default_factory=list)


@dataclass
class Sync:
    pass


@dataclass
class Poll:
    # Lowest and highest universe asked for, or None for "everybody".
    target: tuple | None = None


@dataclass
class Other:
    opcode: int


def read_message(data, broadcast=None):
    """Return a Dmx, Sync, Poll or Other, or raise Refused.

    broadcast: True if it was sent to every machine, False if only to us,
    None if this computer cannot tell.
    """
    if len(data) < 10:
        raise Refused("Message cut short: the start is not complete")
    if data[:8] != ID:
        raise Refused('Does not start with "Art-Net"')

    opcode = data[8] | data[9] << 8
    known = OTHER_OPCODES | {OP_POLL, OP_DMX, OP_SYNC}
    if opcode not in known:
        if (data[9] | data[8] << 8) in known:
            raise Refused("Message type has its two bytes in the wrong order")
        raise Refused(f"Unknown message type 0x{opcode:04X}")
    if opcode in OTHER_OPCODES:
        return Other(opcode)

    if len(data) < 12:
        raise Refused("Message cut short: no protocol version")
    if (data[10] << 8 | data[11]) < PROTOCOL_VERSION:
        raise Refused("Protocol version is lower than 14")

    if opcode == OP_DMX:
        return _read_dmx(data, broadcast)
    if opcode == OP_SYNC:
        if len(data) < SYNC_SIZE:
            raise Refused("ArtSync is cut short")
        return Sync()
    return _read_poll(data)


def _read_dmx(data, broadcast):
    if len(data) < DMX_HEADER_SIZE:
        raise Refused("ArtDmx is cut short: the header is not complete")
    if broadcast:
        raise Refused("ArtDmx was broadcast to every machine")
    if data[15] > 127:
        raise Refused("Universe number does not fit in 15 bits")

    length = data[16] << 8 | data[17]
    swapped = data[17] << 8 | data[16]
    carried = len(data) - DMX_HEADER_SIZE
    # 512 with its bytes swapped reads as 2, a legal length, so comparing with
    # what the message really carries is the only way to catch it.
    if length != carried and swapped == carried and _legal(swapped):
        raise Refused("Length has its two bytes in the wrong order")
    if not 2 <= length <= 512:
        raise Refused("Length is not between 2 and 512")
    if length % 2:
        raise Refused("Length is an odd number")
    if carried < length:
        raise Refused("ArtDmx carries fewer values than it says")

    universe = data[15] << 8 | data[14]
    message = Dmx(data[12], universe, bytes(data[18:18 + length]))
    if carried > length:
        message.remarks.append("ArtDmx has extra bytes at the end")
    if universe == 0:
        message.remarks.append("Universe 0 should no longer be used")
    if message.sequence == 0:
        message.remarks.append("No sequence number: late messages cannot be noticed")
    return message


def _legal(length):
    return 2 <= length <= 512 and length % 2 == 0


def _read_poll(data):
    if len(data) < POLL_SIZE:
        raise Refused("ArtPoll is cut short")
    if data[12] & 0x20 and len(data) >= 18:
        top = data[14] << 8 | data[15]
        bottom = data[16] << 8 | data[17]
        return Poll((bottom, top))
    return Poll()


def poll_replies(ip, universes, refresh_rate, reply_count):
    """The ArtPollReply messages that announce our universes.

    One reply can only name 4 universes that share their upper 11 bits.
    """
    groups = {}
    for universe in sorted(universes):
        groups.setdefault(universe >> 4, []).append(universe & 0x0F)
    pages = [(upper, low[i:i + 4])
             for upper, low in groups.items() for i in range(0, len(low), 4)]
    address = bytes(int(part) for part in ip.split("."))
    return [_poll_reply(address, upper, low, index, refresh_rate, reply_count)
            for index, (upper, low) in enumerate(pages, start=1)]


def _poll_reply(address, upper, low, bind_index, refresh_rate, reply_count):
    count = len(low)

    def four(value):
        return bytes([value] * count + [0] * (4 - count))

    def text(value, size):
        return value.encode("ascii")[:size - 1].ljust(size, b"\0")

    reply = b"".join([
        ID,
        OP_POLL_REPLY.to_bytes(2, "little"),
        address,
        ART_NET_PORT.to_bytes(2, "little"),
        bytes([0, 1]),                      # our version
        bytes([upper >> 4 & 0x7F, upper & 0x0F]),
        bytes([0x00, 0xFF]),                # OEM code: unknown
        bytes([0, 0]),                      # UBEA version, Status1
        bytes([0, 0]),                      # ESTA manufacturer: none
        text("Fake controller", 18),
        text("Vialactee fake controller (test program)", 64),
        text(f"#0001 [{reply_count % 10000:04d}] Ready", 64),
        bytes([0, count]),
        four(0x80),                         # can output DMX512 from Art-Net
        bytes(4),                           # GoodInput
        four(0x80),                         # GoodOutputA: data is going out
        bytes(4),                           # SwIn
        bytes(low + [0] * (4 - count)),     # SwOut
        bytes(3 + 3),                       # AcnPriority, SwMacro, SwRemote, spare
        bytes([0]),                         # Style: StNode
        bytes(6),                           # MAC: not given
        address,
        bytes([bind_index]),
        bytes([0x08]),                      # Status2: 15-bit universes
        four(0x80),                         # GoodOutputB: no RDM
        bytes([0]),                         # Status3: holds the last picture
        bytes(6),                           # DefaultRespUID
        bytes(2),                           # User
        refresh_rate.to_bytes(2, "big"),
        bytes([0]),                         # BackgroundQueuePolicy
        bytes(10),
    ])
    return reply
