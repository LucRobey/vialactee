"""Light Guard. Start it, and the app with it:

    python -m light_guard --app

What follows `--app` goes to the app, such as `--app --song Palladium.mp3`. Without it,
start the app yourself with `python Main.py --light-guard`.
"""
import argparse
import queue
import select
import signal
import socket
import sys
import threading
import time
from pathlib import Path

from light_guard import lamp_patch, show_memory
from light_guard.app_keeper import AppKeeper
from light_guard.app_link import AppLink
from light_guard.chandelier import Chandelier
from light_guard.connection import Changer, Connection
from light_guard.full_app import FullApp
from light_guard.keyboard import keyboard
from light_guard.keys_memory import KeysMemory
from light_guard.light import HOLD_S, Light
from light_guard.page import Desk, open_page
from light_guard.patch_desk import PatchDesk
from light_guard.pictures import BIGGEST_MESSAGE, GUARD_ADDRESS, PictureReader
from light_guard.pin import Pin
from light_guard.settings import FILE, WrongSettings, read_settings

PICTURES_PER_SECOND = 40        # the most that a common controller accepts
BRIGHTNESS_STEP = 5
SECOND_APP_NOTE_S = 5
CHANGE_WAIT_S = 3
DO_NOT_RESTART = 2              # start_show.bat stops on this code: a person must act
PROJECT = Path(__file__).resolve().parents[1]
HELP = ("Keys: B Blackout   P plain light   T lamp test   + and - brightness\n"
        "      R start the app again   Ctrl+C stop\n"
        "Click in this window first: the keys only work here.")


class LightGuard(threading.Thread):
    """Sends the light on its own clock, whatever the app or the screen do."""

    def __init__(self, inbox, reader, connection, light, strips):
        super().__init__(daemon=True)
        self.failure = None
        self.sent = b""          # the last light, for the page
        self._sent_with = None   # the same, with the wiring it was made for
        self._inbox = inbox
        self._reader = reader
        self._connection = connection
        self._changer = Changer(strips)
        self._wishes = queue.SimpleQueue()
        self._wish = None
        self._light = light
        self._stop_asked = threading.Event()

    def run(self):
        try:
            next_time = time.perf_counter()
            while not self._stop_asked.is_set():
                self._receive_until(next_time)
                now = time.perf_counter()
                self._change(now)
                self._send(now)
                self.sender.answers.step(now)
                next_time = max(next_time + 1 / PICTURES_PER_SECOND, now)
        except Exception as error:
            self.failure = error
            raise

    @property
    def sender(self):
        return self._connection.sender

    def change(self, settings, check=None, strips=None):
        """Use these settings, and show this check, from the next picture on.

        `strips` is given when the chandelier changes: the lamps of the app on each output.

        Waits until it is done. Returns why not, or "": then the old ones still play.
        """
        answer = queue.SimpleQueue()
        self._wishes.put((settings, check, strips, time.perf_counter() + CHANGE_WAIT_S, answer))
        try:
            return answer.get(timeout=CHANGE_WAIT_S + 1)
        except queue.Empty:
            return "Light Guard does not answer."

    def _change(self, now):
        """At most one wish between two pictures."""
        if self._wish is None:
            try:
                self._wish = self._wishes.get_nowait()
            except queue.Empty:
                return
        settings, check, strips, too_late, answer = self._wish
        if now > too_late:          # nobody waits for it any more
            self._wish = None
            return
        if self._changer.must_wait(self._connection, settings, now, strips):
            return
        self._wish = None
        try:
            self._connection = self._changer.do(self._connection, settings, self._light, check, strips)
            if strips is not None:
                self._reader.change_lamps(sum(strips))
            answer.put("")
        except (OSError, ValueError) as error:
            answer.put(f"Cannot send to {settings.controller_ip}: {error}.")

    def _send(self, now):
        self.sent = self._light.at(now)
        wiring = self._connection.wiring
        self._sent_with = (wiring, self.sent)
        self.sender.send(wiring.to_controller(self.sent))

    def whole_picture(self):
        """The last light for every lamp of the chandelier, connected or not."""
        if self._sent_with is None:
            return b""
        wiring, light = self._sent_with     # read once: the other thread may change it
        return wiring.whole(light)

    def _receive_until(self, moment):
        while True:
            wait = max(0.0, moment - time.perf_counter())
            if not select.select([self._inbox], [], [], wait)[0]:
                return
            now = time.perf_counter()
            picture = self._reader.read(self._inbox.recv(BIGGEST_MESSAGE), now)
            if picture is not None:
                self._light.new_picture(
                    self._connection.wiring.connected(picture), now)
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
        self.sender.close()

    def lamps_answer(self, now):
        """Is the controller there? None when it is too early to know."""
        return False if self.sender.problem else self.sender.answers.answering(now)

    def status(self):
        light = self._light
        lines = [f"{light.describe(time.perf_counter())}, brightness {light.brightness}% "
                 f"(limit {light.brightness_limit}%)"]
        if self.sender.problem:
            lines.append(f"CANNOT SEND to the controller: {self.sender.problem}")
        elif self.lamps_answer(time.perf_counter()) is False:
            lines.append("The controller does not answer: look at its cable and its power.")
        if self._reader.wrong_size:
            lines.append(f"The app has {self._reader.wrong_size} lamps and Light Guard "
                         f"{self._reader.lamps}: they do not have the same chandelier.")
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
                        help="the chandelier; the one opened last in the app if not given")
    parser.add_argument("--memory", type=Path, default=show_memory.FOLDER,
                        help="the folder that keeps the show for a restart")
    parser.add_argument("--app", nargs=argparse.REMAINDER,
                        help="start the app too, with the options that follow")
    parser.add_argument("--no-patch", action="store_true",
                        help="ignore the controller and the LEDs chosen in the app; for the trials")
    return parser.parse_args()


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
        light.press_plain(light.blackout or not light.plain_pressed)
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


def watch(guard, keeper, keys_memory, patch_desk, follow, stop_asked):
    """Print the status each time it changes, until something ends."""
    shown = None
    while guard.is_alive() and not stop_asked.wait(0.1):
        status = "\n".join([guard.status(), *(keeper.status() if keeper else [])])
        if status != shown:
            print(status, flush=True)
            shown = status
        keys_memory.save(time.perf_counter())
        patch_desk.forget_lost_phone()
        if news := follow():
            print(news, flush=True)


def use_saved_patch(chosen, settings, strips):
    """(the saved patch or None, the settings to use)."""
    if chosen.no_patch:
        return None, lamp_patch.fit_settings(settings, strips)
    file = chosen.settings.with_name(lamp_patch.FILE_NAME)
    try:
        patch = lamp_patch.saved_patch(file, strips)
    except lamp_patch.WrongPatch as error:
        # Start anyway: the Sound and lamps page, where it is repaired, is served by this program.
        print(f"THE PATCH IS NOT USED. {file}: {error}\n"
              "Choose the LEDs and the controller again on the page 'Sound and lamps' of the app.", flush=True)
        patch = None
    return patch, (lamp_patch.with_patch(settings, patch) if patch
                   else lamp_patch.fit_settings(settings, strips))


def main():
    chosen = options()
    try:
        inbox = open_inbox()
    except OSError as error:
        stop_for_a_person(f"Light Guard is already running on this computer ({error}).")
    try:
        settings = read_settings(chosen.settings)
        chandelier = Chandelier(chosen.profile)
        strips = chandelier.sizes
        patch, in_use = use_saved_patch(chosen, settings, strips)
        connection = Connection(in_use, strips)
    except (WrongSettings, ValueError) as error:
        stop_for_a_person(f"Wrong settings. {error}")
    except OSError as error:
        sys.exit(f"Cannot send Art-Net to {in_use.controller_ip}: {error}\n"
                 "Is another lighting program open?")

    wiring = connection.wiring
    light = Light(wiring.lamps, settings.plain_light, settings.brightness,
                  settings.brightness_limit)
    reader = PictureReader(sum(strips), HOLD_S)
    guard = LightGuard(inbox, reader, connection, light, strips)
    print(f"Light Guard sends {wiring.lamps} lamps to {in_use.controller_ip}, universes "
          f"{wiring.addresses[0][0]} to {wiring.addresses[-1][0]}.\n{HELP}", flush=True)
    memory = chosen.memory.resolve()
    # After the inbox, so that only one Light Guard writes; before the first light.
    keys_memory = KeysMemory(memory, light)
    guard.start()
    keeper = None
    if chosen.app is not None:
        same_profile = ["--profile", chosen.profile] if chosen.profile else []
        keeper = AppKeeper([sys.executable, "Main.py", "--light-guard", "--show-memory",
                            str(memory), *same_profile, *chosen.app],
                           PROJECT, memory, light.last_picture, reader.app_is_gone)
        keeper.start()
    app = AppLink(held=lambda: light.blackout or light.plain_pressed)
    app.start()
    patch_desk = PatchDesk(guard, light, settings, strips,
                           chosen.settings.with_name(lamp_patch.FILE_NAME), patch)
    full_app = FullApp(guard, chandelier.places, patch_desk)
    print(open_page(Desk(guard, light, app, lambda: patch_desk.simulated, keeper), Pin(), settings.page_port,
                    patch_desk, full_app), flush=True)
    stop_asked = threading.Event()
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        with keyboard() as next_key:
            threading.Thread(target=read_keys, args=(next_key, light, keeper, stop_asked),
                             daemon=True).start()
            watch(guard, keeper, keys_memory, patch_desk,
                  lambda: chandelier.follow(patch_desk, full_app, keeper), stop_asked)
    except KeyboardInterrupt:
        pass
    if guard.failure:       # no black here: the controller does what it is set to do
        if keeper:
            keeper.stop()
        sys.exit(f"Light Guard stopped because of a fault: {guard.failure!r}")
    guard.stop()
    if keeper:
        keeper.stop()
    show_memory.new_evening(memory)     # stopped on purpose


if __name__ == "__main__":
    main()
