"""Plays the agreed test to the fake controller and checks its answers.

    python tools/fake_controller/practice.py

It starts a fake controller, sends correct messages, 10 wrong ones, then
pictures that flash 2, 3 and 5 times per second, and prints what it counted.
The messages are built by hand here, without using the controller's own code.
"""
import argparse
import colorsys
import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
SENDER = ("127.0.0.1", 6454)
CONTROLLER = ("127.0.0.2", 6454)
UNIVERSES = (1, 2, 3, 4)
LAMPS = 170
PICTURES_PER_SECOND = 40
SYNC = b"Art-Net\x00\x00\x52\x00\x0e\x00\x00"


def dmx(universe, sequence, values):
    return (b"Art-Net\x00" + b"\x00\x50" + b"\x00\x0e" + bytes([sequence, 0])
            + bytes([universe % 256, universe // 256])
            + bytes([len(values) // 256, len(values) % 256]) + values)


def change(message, position, *new_bytes):
    return message[:position] + bytes(new_bytes) + message[position + len(new_bytes):]


def wrong_messages(late, following):
    """(what is wrong, words expected in the refusal, message, address)."""
    lamps = bytes([255]) * 510
    good = dmx(1, following, lamps)
    full = dmx(1, following, bytes([255]) * 512)
    everybody = ("127.255.255.255", 6454)
    return [
        ("wrong name at the start", "Does not start", change(good, 0, *b"Art-Nut")),
        ("message type bytes swapped", "Message type", change(good, 8, 0x50, 0x00)),
        ("protocol version 13", "Protocol version", change(good, 11, 13)),
        ("length bytes swapped (510)", "Length has", change(good, 16, 0xFE, 0x01)),
        ("length bytes swapped (512)", "Length has", change(full, 16, 0x00, 0x02)),
        ("odd length", "odd number", dmx(1, following, bytes([255]) * 509)),
        ("fewer values than announced", "fewer values", good[:118]),
        ("header cut short", "header is not complete", good[:15]),
        ("late message", "Late message", dmx(1, late, lamps)),
        ("broadcast to every machine", "broadcast", good, everybody),
    ]


class Player:
    def __init__(self, page):
        self.page = page
        self.sequence = 0
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        if sys.platform != "win32":
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(SENDER)
        self.next_picture = time.perf_counter()

    def state(self):
        with urllib.request.urlopen(self.page + "/state", timeout=5) as answer:
            return json.load(answer)

    def start_again(self):
        urllib.request.urlopen(self.page + "/start-again", data=b"", timeout=5).read()

    def picture(self, universes_values):
        self.next_picture = max(self.next_picture + 1 / PICTURES_PER_SECOND,
                                time.perf_counter() - 0.1)
        time.sleep(max(0, self.next_picture - time.perf_counter()))
        self.sequence = self.sequence % 255 + 1
        for universe, values in zip(UNIVERSES, universes_values):
            self.sock.sendto(dmx(universe, self.sequence, values), CONTROLLER)
        self.sock.sendto(SYNC, CONTROLLER)

    def rainbow(self, seconds):
        for step in range(int(seconds * PICTURES_PER_SECOND)):
            line = b"".join(
                bytes(int(120 * c) for c in colorsys.hsv_to_rgb(
                    (lamp / (LAMPS * 4) + step / 400) % 1, 1, 1))
                for lamp in range(LAMPS * 4))
            self.picture([line[i * 510:(i + 1) * 510] for i in range(4)])
        return int(seconds * PICTURES_PER_SECOND)

    def flashing(self, per_second, seconds):
        for step in range(int(seconds * PICTURES_PER_SECOND)):
            lit = step / PICTURES_PER_SECOND * per_second % 1 < 0.5
            self.picture([bytes([200 if lit else 0]) * 510] * 4)


def play(player, results):
    def result(name, passed, detail):
        results.append(passed)
        print(f"{'PASS' if passed else 'FAIL'}  {name}: {detail}", flush=True)

    player.start_again()
    sent = player.rainbow(5) * 5       # 4 universes and one ArtSync
    time.sleep(0.2)
    state = player.state()
    result("Correct messages",
           (state["accepted"], state["refused"], state["remarks"]) == (sent, 0, 0),
           f"{sent} sent, {state['accepted']} accepted, {state['refused']} refused, "
           f"{state['remarks']} remarks")

    late = player.sequence - 3
    for what, words, message, *address in wrong_messages(late, player.sequence + 1):
        player.start_again()
        before = player.state()["universes"]
        player.sock.sendto(message, address[0] if address else CONTROLLER)
        time.sleep(0.05)
        state = player.state()
        reasons = [note["text"] for note in state["refusals"]]
        unchanged = ([u["shown"] for u in before]
                     == [u["shown"] for u in state["universes"]])
        result(f"Wrong message, {what}",
               state["refused"] == 1 and state["accepted"] == 0 and unchanged
               and words in "".join(reasons),
               f"refused: {reasons[0]}" if reasons else "NOT refused")

    for per_second in (2, 3, 5):
        player.rainbow(1.5)
        player.flashing(0, 0.5)
        player.start_again()
        player.flashing(per_second, 5)
        state = player.state()
        counted = state["most_flashes"]
        alarm = any("More than 3 flashes" in n["text"] for n in state["remark_list"])
        result(f"Flashing {per_second} times per second",
               counted == per_second and alarm == (per_second > 3),
               f"{counted} counted, alarm {'on' if alarm else 'off'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--keep-open", action="store_true",
                        help="leave the fake controller open at the end")
    parser.add_argument("--record", help="CSV file for the accepted pictures")
    chosen = parser.parse_args()

    # Elsewhere than on Windows, one address alone never receives broadcasts.
    listen = CONTROLLER[0] if sys.platform == "win32" else "0.0.0.0"
    command = [sys.executable, str(HERE), "--listen", listen]
    if chosen.no_browser:
        command.append("--no-browser")
    if chosen.record:
        command += ["--record", chosen.record]
    controller = subprocess.Popen(command)
    results = []
    print("The lamps on the page will flash up to 5 times per second at the end.")
    try:
        player = Player("http://127.0.0.1:8017")
        for _ in range(50):
            try:
                player.state()
                break
            except OSError:
                if controller.poll() is not None:
                    sys.exit("The fake controller did not start.")
                time.sleep(0.2)
        play(player, results)
        passed = sum(results)
        print(f"\n{passed} of {len(results)} checks passed")
        if chosen.keep_open:
            print("The fake controller stays open. Press Ctrl+C to close it.")
            controller.wait()
    except KeyboardInterrupt:
        pass
    finally:
        controller.terminate()
        controller.wait()
    sys.exit(0 if results and all(results) else 1)


if __name__ == "__main__":
    main()
