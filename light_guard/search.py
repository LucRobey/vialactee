"""Finds the Art-Net controllers on every network of this computer."""
import re
import select
import socket
import time

from light_guard import artnet
from light_guard.answers import ANSWER_START, MESSAGES_PER_STEP, QUESTION

WAIT_S = 3.0        # the specification gives a controller up to 3 seconds
MOST_CARDS = 16
NAME = slice(26, 44)        # its short name, in an ArtPollReply


def everyone_near(address):
    """Where to ask. The size of a network is not known here, so the usual ones are tried."""
    a, b, c, _ = address.split(".")
    return ["255.255.255.255", f"{a}.{b}.{c}.255", f"{a}.{b}.255.255", f"{a}.255.255.255"]


def own_addresses():
    try:
        addresses = socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        return []
    return [address for address in addresses if not address.startswith("127.")][:MOST_CARDS]


def name_of(message):
    text = message[NAME].split(b"\0")[0].decode("ascii", "ignore")
    return re.sub(r"[^ -~]", "", text).strip()


def ask(sock, address):
    for everyone in everyone_near(address):
        try:
            sock.sendto(QUESTION, (everyone, artnet.PORT))
        except OSError:         # this network does not exist here
            pass


def search(sender, wait_s=WAIT_S):
    """{address: name}. `sender` keeps the port of its own network card, so it asks there."""
    found = {}
    sender.answers.found.clear()
    if not sender.send_from.startswith("127."):
        ask(sender.sock, sender.send_from)
    others = []
    try:
        for address in own_addresses():
            if address == sender.send_from:
                continue
            try:
                others.append(artnet.open_socket(address))
            except OSError:     # another program has it
                continue
            ask(others[-1], address)
        end = time.monotonic() + wait_s
        while (left := end - time.monotonic()) > 0:
            if not others:
                time.sleep(left)
                break
            for sock in select.select(others, [], [], left)[0]:
                _read(sock, found)
    finally:
        for sock in others:
            sock.close()
    for address, message in dict(sender.answers.found).items():
        found[address] = name_of(message)
    return found


def _read(sock, found):
    for _ in range(MESSAGES_PER_STEP):
        try:
            message, sender = sock.recvfrom(2048)
        except ConnectionError:
            continue
        except OSError:
            return
        if message.startswith(ANSWER_START):
            found[sender[0]] = name_of(message)
