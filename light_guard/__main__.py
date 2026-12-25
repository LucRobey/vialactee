"""Light Guard. Start it, and the app with it:

    python -m light_guard --app

What follows `--app` goes to the app, such as `--app --song Palladium.mp3`. Without it,
start the app yourself with `python Main.py --light-guard`.
"""
import argparse
import json
import select
import signal
import socket
import sys
import threading
import time
from pathlib import Path

from light_guard import artnet, show_memory
from light_guard.app_keeper import AppKeeper
from light_guard.app_link import AppLink
from light_guard.keyboard import keyboard
from light_guard.keys_memory import KeysMemory
from light_guard.light import HOLD_S, Light
from light_guard.page import Desk, open_page
from light_guard.pictures import BIGGEST_MESSAGE, GUARD_ADDRESS, PictureReader
from light_guard.pin import Pin
from light_guard.settings import FILE, WrongSettings, read_settings, strip_sizes
from light_guard.wiring import Wiring

PICTURES_PER_SECOND = 40        # the most that a common controller accepts
BRIGHTNESS_STEP = 5
SECOND_APP_NOTE_S = 5
DO_NOT_RESTART = 2              # start_show.bat stops on this code: a person must act
PROJECT = Path(__file__).resolve().parents[1]
HELP = ("Keys: B Blackout   P plain light   T lamp test   + and - brightness\n"
        "      R start the app again   Ctrl+C stop\n"
        "Click in this window first: the keys only work here.")


class LightGuard(threading.Thread):
    """Sends the light on its own clock, whatever the app or the screen do."""

    def __init__(self, inbox, reader, wiring, light, sender):
        super().__init__(daemon=True)
        self.failure = None
        self.sent = b""          # the last light, for the page
        self._inbox = inbox
        self._reader = reader
        self._wiring = wiring
        self._light = light
        self._sender = sender
        self._stop_asked = threading.Event()

    def run(self):
        try:
            next_time = time.perf_counter()
            while not self._stop_asked.is_set():
                self._receive_until(next_time)
                now = time.perf_counter()
                self._send(now)
                self._sender.answers.step(now)
                next_time = max(next_time + 1 / PICTURES_PER_SECOND, now)
        except Exception as error:
            self.failure = error
            raise

    def _send(self, now):
        self.sent = self._light.at(now)
        self._sender.send(self._wiring.to_controller(self.sent))

    def _receive_until(self, moment):
        while True:
            wait = max(0.0, moment - time.perf_counter())
            if not select.select([self._inbox], [], [], wait)[0]:
                return
            now = time.perf_counter()
            picture = self._reader.read(self._inbox.recv(BIGGEST_MESSAGE), now)
            if picture is not None:
                self._light.new_picture(self._wiring.connected(picture), now)
            if now >= moment:       # a flood of messages must not stop the light
                return

    def stop(self):
        """Stop on black, so that no controller keeps a half-finished picture."""
        self._stop_asked.set()
        self.join()
        self._light.blackout = True
        for _ in range(3):
            self._send(time.perf_counter())
            time.sleep(1 / PICTURES_PER_SECOND)
        self._sender.close()

    def lamps_answer(self, now):
        """Is the controller there? None when it is too early to know."""
        return False if self._sender.problem else self._sender.answers.answering(now)

    def status(self):
        light = self._light
        lines = [f"{light.describe(time.perf_counter())}, brightness {light.brightness}% "
                 f"(limit {light.brightness_limit}%)"]
        if self._sender.problem:
            lines.append(f"CANNOT SEND to the controller: {self._sender.problem}")
        elif self.lamps_answer(time.perf_counter()) is False:
            lines.append("The controller does not answer: look at its cable and its power.")
        if self._reader.wrong_size:
            lines.append(f"The app has {self._reader.wrong_size} lamps and Light Guard "
                         f"{self._reader.lamps}: start both with the same --profile.")
        if time.perf_counter() - self._reader.second_app_time < SECOND_APP_NOTE_S:
            lines.append("A second app was refused: only one can play.")
        return "\n".join(lines)


def stop_for_a_person(text):
    print(text, file=sys.stderr, flush=True)
    sys.exit(DO_NOT_RESTART)


def options():
    parser = argparse.ArgumentParser(description="Light Guard: sends the light to the lamps")
    parser.add_argument("--settings", type=Path, default=FILE)
    parser.add_argument("--profile", choices=("full", "small"),
                        help="the chandelier; the one of config/app_config.json if not given")
    parser.add_argument("--memory", type=Path, default=show_memory.FOLDER,
                        help="the folder that keeps the show for a restart")
    parser.add_argument("--app", nargs=argparse.REMAINDER,
                        help="start the app too, with the options that follow")
    return parser.parse_args()


def chosen_profile():
    try:
        app = json.loads(FILE.with_name("app_config.json").read_text(encoding="utf-8"))
        return app.get("hardware_profile", "full")
    except (OSError, ValueError):       # the light must start without the app
        return "full"


def open_inbox():
    """Also the lock: this address can only be taken once on a computer."""
    inbox = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if sys.platform == "win32":
        inbox.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    inbox.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
    inbox.bind(GUARD_ADDRESS)
    return inbox


def press(key, light):
    if key in "bB":
        light.blackout = not light.blackout
    elif key in "pP":
        light.plain_pressed = not light.plain_pressed
    elif key in "tT":
        light.testing = not light.testing
    elif key in "+=":
        light.set_brightness(light.brightness + BRIGHTNESS_STEP)
    elif key == "-":
        light.set_brightness(light.brightness - BRIGHTNESS_STEP)


def read_keys(next_key, light, keeper, stop_asked):
    while key := next_key():
        if key == "\x03":               # Windows gives Ctrl+C as a key here
            stop_asked.set()
        elif key in ("\x00", "\xe0"):   # an arrow or F key: two codes, not for us
            next_key()
        elif key in "rR":
            if keeper:
                keeper.restart()
        else:
            press(key, light)


def watch(guard, keeper, keys_memory, stop_asked):
    """Print the status each time it changes, until something ends."""
    shown = None
    while guard.is_alive() and not stop_asked.wait(0.1):
        status = "\n".join([guard.status(), *(keeper.status() if keeper else [])])
        if status != shown:
            print(status, flush=True)
            shown = status
        keys_memory.save(time.perf_counter())


def main():
    chosen = options()
    try:
        settings = read_settings(chosen.settings)
        strips = strip_sizes(chosen.profile or chosen_profile())
        wiring = Wiring(strips, settings.first_universe, settings.colour_order,
                        None if settings.connected_lamps == "all"
                        else settings.connected_lamps)
    except (WrongSettings, ValueError) as error:
        stop_for_a_person(f"Wrong settings. {error}")
    try:
        inbox = open_inbox()
    except OSError as error:
        stop_for_a_person(f"Light Guard is already running on this computer ({error}).")
    try:
        send_from = settings.send_from
        if send_from == "auto":
            send_from = artnet.own_address_towards(settings.controller_ip)
        sender = artnet.Sender(
            settings.controller_ip, send_from, wiring.addresses,
            None if settings.sync_to == "nobody" else settings.sync_to)
    except OSError as error:
        sys.exit(f"Cannot send Art-Net to {settings.controller_ip}: {error}\n"
                 "Is another lighting program open?")

    light = Light(wiring.lamps, settings.plain_light, settings.brightness,
                  settings.brightness_limit)
    reader = PictureReader(sum(strips), HOLD_S)
    guard = LightGuard(inbox, reader, wiring, light, sender)
    print(f"Light Guard sends {wiring.lamps} lamps to {settings.controller_ip}, universes "
          f"{wiring.addresses[0][0]} to {wiring.addresses[-1][0]}.\n{HELP}", flush=True)
    memory = chosen.memory.resolve()
    # After the inbox, so that only one Light Guard writes; before the first light.
    keys_memory = KeysMemory(memory, light)
    guard.start()
    keeper = None
    if chosen.app is not None:
        profile = ["--profile", chosen.profile] if chosen.profile else []
        keeper = AppKeeper([sys.executable, "Main.py", "--light-guard", "--show-memory",
                            str(memory), *profile, *chosen.app],
                           PROJECT, memory, light.last_picture, reader.app_is_gone)
        keeper.start()
    app = AppLink()
    app.start()
    print(open_page(Desk(guard, light, app), Pin(), settings.page_port), flush=True)
    stop_asked = threading.Event()
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        with keyboard() as next_key:
            threading.Thread(target=read_keys, args=(next_key, light, keeper, stop_asked),
                             daemon=True).start()
            watch(guard, keeper, keys_memory, stop_asked)
    except KeyboardInterrupt:
        pass
    if guard.failure:       # no black here: the controller does what it is set to do
        if keeper:
            keeper.stop()
        sys.exit(f"Light Guard stopped because of a fault: {guard.failure!r}")
    guard.stop()
    if keeper:
        keeper.stop()
    show_memory.forget(memory)      # stopped on purpose: the next start is a new evening


if __name__ == "__main__":
    main()
