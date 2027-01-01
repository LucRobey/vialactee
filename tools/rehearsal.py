"""Rehearses the failure evening and the 4-hour show, without lamps, and writes a result page.

    python tools/rehearsal.py                   the failures, each twice (about 15 minutes)
    python tools/rehearsal.py --hours 4         a show with a failure every 8 minutes

The real app and Light Guard play, started by start_show.bat on Windows. The lamps are those of a
simulated MADRIX NEBULA: the fake controller, with what a NEBULA does when no signal comes. It
keeps the last picture in the first round, and goes dark after 1 second in the second.

It is silent and opens no window. The music is given to the app as if it came from a USB sound
input, and goes on by the clock when the app is away. It works on a copy of the project.

What it cannot show: real lamps, a real NEBULA, a real network cable (Windows says at once that a
real one is out, here the messages are only lost), and a real power cut.
"""
import argparse
import collections
import html
import json
import os
import platform
import queue
import random
import re
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(ROOT / "tools" / "fake_controller"))
from controller import Controller
from light_guard.app_link import AppLink
from network import Receiver, open_socket
from restart_trial import COPIED

SONGS = ROOT / "assets" / "musics" / "mp3_files"
WINDOWS = sys.platform == "win32"
FIRST_UNIVERSES = (1, 7)        # a NEBULA with 6 universes on each output
UNIVERSES = (1, 2, 3, 4, 5, 7, 8, 9, 10)
PLACES = ("Test Day", "Test Day Room")
NO_SIGNAL = ("keeps the last picture", "goes dark after 1 s")
DARK_AFTER_S = 1.0
BACK_S = 10.0
FROZEN_S = 10.0                 # the lamps may not stand still longer, outside a failure
FAILURE_EVERY_S = 480

Check = collections.namedtuple("Check", "when name passed measured limit")


# ---- the simulated NEBULA -------------------------------------------------------------

class Nebula(threading.Thread):
    """The fake controller, with a cable, a power switch and a choice for "no signal"."""

    def __init__(self, brightest):
        super().__init__(daemon=True)
        self.cable = self.power = True
        self.no_signal = NO_SIGNAL[0]
        self.controller = Controller(UNIVERSES)
        self._sock = open_socket("127.0.0.2", 6454)
        self._receiver = Receiver(self._sock)
        self._brightest = brightest
        self._lock = threading.Lock()
        self._picture = b""
        self._last_message = None
        self._dark = False
        self._end = False
        self.start_again()

    def start_again(self):
        """New counts, for the next failure."""
        with self._lock:
            now = time.perf_counter()
            self.controller.start_again(now)
            self.changes = collections.deque(maxlen=400)    # moments when the picture changed
            self.changes.append(now)
            self.longest_gap = self.longest_still = 0.0
            self.too_bright = 0
            self._last_message = now

    def run(self):
        while not self._end:
            received = self._receiver.next(0.02)
            now = time.perf_counter()
            with self._lock:
                if received and self.cable and self.power:
                    data, (ip, port), broadcast = received
                    accepted = self.controller.receive(data, ip, port, now, broadcast)
                    if accepted == "accepted" and data[8:10] == b"\x00\x50":
                        self.longest_gap = max(self.longest_gap, now - self._last_message)
                        self._last_message = now
                        self._dark = False
                        if data[14] == UNIVERSES[-1]:
                            self._look(now)
                else:
                    self.controller.tick(now)
                    self._without_signal(now)
                replies = self.controller.due_replies(now)
            for reply, ip in replies:
                if self.cable and self.power:
                    try:
                        self._sock.sendto(reply, (ip, 6454))
                    except OSError:
                        pass

    def _without_signal(self, now):
        late = now - self._last_message > DARK_AFTER_S and self.no_signal == NO_SIGNAL[1]
        if self._dark or not (late or not self.power):
            return
        self._dark = True
        for universe in self.controller._universes.values():
            self.controller._show(universe, bytes(len(universe.shown)), now)
        self._look(now)

    def _look(self, now):
        picture = b"".join(u.shown for u in self.controller._universes.values())
        self.too_bright = max(self.too_bright, max(picture))
        if picture != self._picture:
            self.longest_still = max(self.longest_still, now - self.changes[-1])
            self.changes.append(now)
            self._picture = picture

    def lamps(self):
        return np.frombuffer(self._picture, np.uint8)

    def moves_since(self, moment):
        """The picture changed at least 3 times after `moment`. Some effects only move on a beat."""
        return sum(change > moment for change in list(self.changes)) >= 3

    def close(self):
        self._end = True
        self.join()
        self._sock.close()


# ---- the show -------------------------------------------------------------------------

def programs(*words):
    """The process numbers of the Python programs whose command has all these words."""
    if WINDOWS:
        question = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' } "
                    "| ForEach-Object { \"$($_.ProcessId) $($_.CommandLine)\" }")
        lines = subprocess.run(["powershell", "-NoProfile", "-Command", question],
                               capture_output=True, text=True).stdout.splitlines()
    else:
        lines = subprocess.run(["ps", "-eo", "pid=,args="], capture_output=True,
                               text=True).stdout.splitlines()
        lines = [line for line in lines if re.match(r"\s*\d+ \S*python", line)]
    return [int(line.split()[0]) for line in lines if all(word in line for word in words)]


def app_programs():
    return programs("Main.py", "--show-memory")


def second_app_programs():
    return [n for n in programs("Main.py", "--light-guard") if n not in app_programs()]


def guard_programs():
    return programs("light_guard", "--app")


def kill(numbers):
    for number in reversed(sorted(numbers)):
        try:
            os.kill(number, 9)
        except OSError:
            pass


def memory_mb(numbers):
    if WINDOWS:
        answer = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-Process -Id {','.join(map(str, numbers))} -ErrorAction SilentlyContinue "
             "| Measure-Object WorkingSet64 -Sum).Sum"], capture_output=True, text=True).stdout
        return int(answer or 0) / 1e6
    total = 0
    for number in numbers:
        try:
            pages = Path(f"/proc/{number}/statm").read_text().split()[1]
        except OSError:
            continue
        total += int(pages) * 4096
    return total / 1e6


class Show:
    """start_show.bat, and what Light Guard prints."""

    def __init__(self, folder, orders):
        self._folder = folder
        self._orders = orders
        self._environment = {**os.environ, "REHEARSAL_FOLDER": str(orders),
                             "SDL_VIDEODRIVER": "dummy", "PYTHONUNBUFFERED": "1",
                             "PATH": str(Path(sys.executable).parent) + os.pathsep
                             + os.environ["PATH"]}
        self.lines = []             # (moment, text)
        self._program = None

    def start(self):
        options = ["--live", "usb"]
        if WINDOWS:
            command = ["cmd", "/c", "start_show.bat", *options]
        else:
            command = ["sh", "-c", 'while :; do python -m light_guard --app "$@"; code=$?; '
                       '[ $code = 0 ] && break; [ $code = 2 ] && break; sleep 1; done', "show",
                       *options]
        self._program = subprocess.Popen(
            command, cwd=self._folder, env=self._environment, text=True, encoding="utf-8",
            errors="replace", stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT)
        threading.Thread(target=self._listen, args=(self._program,), daemon=True).start()

    def _listen(self, program):
        for line in program.stdout:
            self.lines.append((time.perf_counter(), line.strip()))

    def said(self, text, since):
        """When Light Guard printed this for the first time since a moment, or None."""
        return next((at for at, line in list(self.lines) if at >= since and text in line), None)

    def wait_for(self, text, since, seconds):
        while time.perf_counter() < since + seconds:
            if (at := self.said(text, since)) is not None:
                return at
            time.sleep(0.05)
        return None

    def cut_power(self):
        """Everything at once, the window first so that nothing is started again."""
        numbers = [*guard_programs(), *app_programs()]
        self._program.kill()
        kill(numbers)
        self._program.wait()

    def stop(self):
        if self._program.poll() is None:
            self._program.stdin.write("\x03")
            self._program.stdin.flush()
            try:
                self._program.wait(15)
                return True
            except subprocess.TimeoutExpired:
                self.cut_power()
        return False

    def second(self, *command, find, seconds=15):
        """Another program of the show for a while. Returns its exit code, or None if it stayed."""
        program = subprocess.Popen([sys.executable, *command], cwd=self._folder,
                                   env=self._environment, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            return program.wait(seconds)
        except subprocess.TimeoutExpired:
            kill(find())
            program.kill()
            program.wait()
            return None

    def events(self, what, since):
        """What the copy of the app noted since this moment (of time.time)."""
        try:
            lines = (self._orders / "events.txt").read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        events = [json.loads(line) for line in lines if line.endswith("}")]
        return [e for e in events if e["what"] == what and e["time"] >= since]

    def wait_for_event(self, what, since, seconds):
        while time.time() < since + seconds:
            if found := self.events(what, since):
                return found[0]
            time.sleep(0.05)
        return None

    def place(self):
        try:
            return json.loads((self._folder / "show_memory" / "show.json")
                              .read_text(encoding="utf-8")).get("place")
        except (OSError, ValueError):
            return None


def copy_project(folder, orders):
    folder.mkdir()
    orders.mkdir()
    for name in COPIED:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, folder / name,
                            ignore=shutil.ignore_patterns("__pycache__", "node_modules",
                                                          "patch.json", "page_pin.json", "sound_input.json",
                                                          "setups"))
        else:
            shutil.copy(source, folder / name)
    shutil.copy(ROOT / "start_show.bat", folder)
    shutil.copy(ROOT / "tools" / "rehearsal_hooks.py", folder)
    main = folder / "Main.py"
    main.write_text("import rehearsal_hooks\n" + main.read_text(encoding="utf-8"),
                    encoding="utf-8")
    file = folder / "config" / "light_guard.json"
    settings = json.loads(file.read_text(encoding="utf-8"))
    settings.update(controller_ip="127.0.0.2", first_universe=list(FIRST_UNIVERSES),
                    connected_lamps="all", colour_order="RGB", sync_to="nobody")
    file.write_text(json.dumps(settings), encoding="utf-8")
    return settings


def write_songs(orders, number_of_songs):
    import soundfile
    songs = []
    for path in sorted(SONGS.glob("*.mp3")):
        about = soundfile.info(str(path))
        if about.samplerate == 44100:
            songs.append({"path": str(path), "seconds": about.frames / 44100 - 0.1})
    random.Random(1).shuffle(songs)
    if not songs:
        sys.exit(f"There is no song in {SONGS}.")
    songs = songs[:number_of_songs]
    (orders / "songs.json").write_text(json.dumps({"begin": time.time(), "songs": songs}),
                                       encoding="utf-8")
    return len(songs)


# ---- the failures ---------------------------------------------------------------------

class Rehearsal:
    def __init__(self, folder, orders, settings):
        self.orders = orders
        self.show = Show(folder, orders)
        self.limit = int(255 * settings["brightness_limit"] / 100)
        self.nebula = Nebula(self.limit)
        self.nebula.start()
        self.plain = np.tile([int(v * settings["brightness"] / 100)
                              for v in settings["plain_light"]], 1304)
        self.checks = []
        self.begin = time.perf_counter()
        self.name = ""
        self.expected_stops = 0
        self.app = AppLink()

    def check(self, passed, measured, limit, more=""):
        name = self.name + (f": {more}" if more else "")
        minutes, seconds = divmod(int(time.perf_counter() - self.begin), 60)
        self.checks.append(Check(f"{minutes}:{seconds:02}", name, bool(passed), measured, limit))
        print(f"  {'pass' if passed else 'FAIL'}  {name}: {measured} (limit: {limit})", flush=True)

    # Each failure returns nothing and adds its own checks.

    def start(self):
        self.name = "Start"
        since = time.perf_counter()
        self.show.start()
        back = self.show_is_back(since, 60)
        self.check(back is not None, seconds(back), "60 s", "the show plays")
        if back is None:
            print("\n".join(line for _, line in self.show.lines[-30:]))
            raise SystemExit("The show does not start.")
        time.sleep(3)

    def choose_place(self, name):
        for _ in range(5):
            if (self.app.ask("start_storage_place", name=name) or {}).get("applied"):
                time.sleep(3)
                return
            time.sleep(1)
        self.name = f"Storage Place {name}"
        self.check(False, "refused or no answer", "started")

    def show_is_back(self, since, wait):
        """Seconds from `since` until the app's picture is on the lamps and moves."""
        while time.perf_counter() < since + wait:
            if self.new_app_plays(since):
                return time.perf_counter() - since
            time.sleep(0.05)
        return None

    def new_app_plays(self, since):
        """An app that started after `since` draws, and the lamps move."""
        now, clock = time.perf_counter(), time.time()
        begun = self.show.events("playing", clock - (now - since))
        return bool(begun) and self.nebula.moves_since(now - (clock - begun[-1]["time"]))

    def broken_effect(self, kind):
        self.name = f"Break an effect ({kind})"
        clock, since = time.time(), time.perf_counter()
        (self.orders / "break").write_text(kind)
        event = self.show.wait_for_event("break", clock, 10)
        time.sleep(5)
        stopped = self.show.said("The app st", since)
        still = max(self.nebula.longest_still, time.perf_counter() - self.nebula.changes[-1])
        self.check(event and not stopped and still < 1,
                   f"{event['effect'] if event else 'no effect broke'}, longest stand-still "
                   f"{still:.1f} s", "the show continues at once")

    def no_music(self, how):
        self.name = "Pause the music" if how == "paused" else "Unplug the sound cable"
        clock = time.time()
        (self.orders / how).touch()
        calm = self.show.wait_for_event("calm", clock, 10)
        self.check(calm and calm["time"] - clock <= 3, seconds(calm and calm["time"] - clock),
                   "3 s", "calm look")
        time.sleep(15)
        stays = not self.show.events("show", clock)
        clock = time.time()
        (self.orders / how).unlink()
        back = self.show.wait_for_event("show", clock, 15)
        self.check(stays and back and back["time"] - clock <= 5,
                   seconds(back and back["time"] - clock), "5 s", "back to the show")

    def network_cable(self, length):
        self.name = f"Pull the network cable for {length} s"
        since = time.perf_counter()
        before = self.nebula.lamps().copy()
        self.nebula.cable = False
        time.sleep(min(length, 1.8))
        during = self.nebula.lamps()
        dark = self.nebula.no_signal == NO_SIGNAL[1]
        self.check(not during.any() if dark else np.any(during) == np.any(before),
                   "dark" if not during.any() else "last picture", self.nebula.no_signal,
                   "the lamps")
        time.sleep(max(0.0, since + length - time.perf_counter()))
        if length > 10:
            told = self.show.said("does not answer", since)
            self.check(told is not None and told - since <= 10,
                       seconds(told and told - since), "10 s", "Light Guard says so")
        self.back_after_plug(lambda: setattr(self.nebula, "cable", True))

    def back_after_plug(self, plug):
        since = time.perf_counter()
        self.nebula.longest_gap = 0.0
        plug()
        self.nebula._last_message = since
        while not self.nebula.moves_since(since) and time.perf_counter() < since + 15:
            time.sleep(0.02)
        back = time.perf_counter() - since
        self.check(back <= 2, seconds(back), "2 s", "back to the show")

    def controller_restart(self):
        self.name = "Turn the controller off for 10 s"
        self.nebula.power = False
        time.sleep(10)
        self.check(not self.nebula.lamps().any(), "dark" if not self.nebula.lamps().any()
                   else "LIT", "dark", "the lamps")
        self.back_after_plug(lambda: setattr(self.nebula, "power", True))

    def second_app(self):
        self.name = "Start the app twice"
        since = time.perf_counter()
        self.show.second("Main.py", "--light-guard", "--live", "usb", find=second_app_programs)
        told = self.show.said("A second app was refused", since)
        fault = self.show.said("The app st", since)
        self.check(told and not fault and self.nebula.longest_still < 3,
                   "refused, the first one plays on" if told and not fault else "NOT refused",
                   "refused, no change")

    def second_guard(self):
        self.name = "Start Light Guard twice"
        code = self.show.second(
            "-m", "light_guard", "--profile", "full",
            find=lambda: programs("light_guard", "--profile"))
        self.check(code == 2 and self.nebula.longest_still < 3,
                   f"exit code {code}", "2: stopped alone, no change")

    def plain_then_back(self, since, place):
        """The app is away: the last picture is held, then plain light, then the show."""
        plain_at = None
        back = None
        while time.perf_counter() < since + 30 and back is None:
            if plain_at is None and np.array_equal(self.nebula.lamps(), self.plain):
                plain_at = time.perf_counter() - since
            if self.new_app_plays(since):
                back = time.perf_counter() - since
            time.sleep(0.02)
        self.check(back and back <= BACK_S, f"{seconds(back)}, plain light "
                   + (f"at {plain_at:.1f} s" if plain_at else "not fully reached"), "10 s, alone",
                   "back to the show")
        self.check(self.nebula.longest_gap <= 0.2, f"{self.nebula.longest_gap:.2f} s", "0.2 s",
                   "longest gap in the light")
        self.same_place(place)

    def same_place(self, place):
        time.sleep(3)
        now = self.show.place()
        self.check(now == place, str(now), str(place), "same Storage Place")

    def app_killed(self):
        self.name = "Kill the app"
        self.expected_stops += 1
        numbers, place, since = app_programs(), self.show.place(), time.perf_counter()
        kill(numbers)
        self.plain_then_back(since, place)

    def effect_stuck(self):
        self.name = "Effect that never ends"
        self.expected_stops += 1
        place, clock = self.show.place(), time.time()
        (self.orders / "stuck").write_text("stuck")
        event = self.show.wait_for_event("stuck", clock, 10)
        since = time.perf_counter()
        self.plain_then_back(since, place)
        told = event and self.show.said(f"The effect {event['effect']} was stuck", since)
        self.check(told, event["effect"] if event else "nothing was stuck",
                   "named by Light Guard", "left out")

    def guard_killed(self):
        self.name = "Kill Light Guard"
        numbers, place, since = guard_programs(), self.show.place(), time.perf_counter()
        kill(numbers)
        back = self.show_is_back(since, 30)
        self.check(back and back <= BACK_S, seconds(back), "10 s, alone", "back to the show")
        self.same_place(place)

    def power_cut(self):
        self.name = "Cut the PC's power (all programs at once)"
        place = self.show.place()
        self.show.cut_power()
        time.sleep(1.5)
        dark = self.nebula.no_signal == NO_SIGNAL[1]
        lit = self.nebula.lamps().any()
        self.check(lit != dark, "last picture" if lit else "dark", self.nebula.no_signal,
                   "the lamps")
        left = [*guard_programs(), *app_programs()]
        self.check(not left, f"{len(left)}", "0", "programs left")
        time.sleep(8)
        since = time.perf_counter()
        self.show.start()
        back = self.show_is_back(since, 60)
        self.check(back and back <= 30, seconds(back), "by hand; 30 s here", "back to the show")
        self.same_place(place)

    # ---- what must be true of every failure -------------------------------------------

    def do(self, failure, *arguments):
        self.nebula.start_again()
        print(f"{failure.__name__.replace('_', ' ')} {' '.join(map(str, arguments))}", flush=True)
        try:
            failure(*arguments)
        finally:
            for name in ("paused", "unplugged", "break", "stuck"):
                (self.orders / name).unlink(missing_ok=True)
        self.always()

    def always(self):
        state = self.nebula.controller.state(time.perf_counter())
        self.check(state["most_flashes"] <= 3, str(state["most_flashes"]),
                   "3 in any second", "most flashes")
        self.check(self.nebula.too_bright <= self.limit,
                   f"{self.nebula.too_bright} of 255", f"{self.limit} (30%)", "brightest lamp")
        self.check(state["refused"] == 0,
                   f"{state['refused']} {[r['text'] for r in state['refusals']] or ''}".strip(),
                   "0", "wrong messages")


def stay_awake():
    """Windows must neither sleep nor turn the screen off. It ends with this program."""
    if WINDOWS:
        import ctypes
        until_i_end, system, screen = 0x80000000, 0x1, 0x2
        if not ctypes.windll.kernel32.SetThreadExecutionState(until_i_end | system | screen):
            print("WARNING: Windows did not accept to stay awake.", flush=True)


def seconds(value):
    return "never" if value is None or value is False else f"{value:.1f} s"


def failure_list(play, number):
    """The plan's failure evening. In this order, there are never 3 stops for one Light Guard."""
    kinds = (("error", "impossible number"), ("too big", "wrong size"))[number]
    return [*((play.broken_effect, kind) for kind in kinds),
            (play.no_music, "paused"), (play.no_music, "unplugged"),
            *((play.network_cable, length) for length in (2, 10, 60)),
            (play.controller_restart,), (play.second_app,), (play.second_guard,),
            (play.app_killed,), (play.effect_stuck,), (play.guard_killed,), (play.power_cut,)]


def failure_evening(play, only=""):
    for number in range(2):
        play.nebula.no_signal = NO_SIGNAL[number]
        play.choose_place(PLACES[number])
        for failure, *arguments in failure_list(play, number):
            if only in failure.__name__:
                play.do(failure, *arguments)
                time.sleep(3)


def long_show(play, hours, folder, every):
    """Failures one by one, and between them nothing may happen."""
    end = time.perf_counter() + hours * 3600
    failures, number, samples = [], 0, []
    while time.perf_counter() < end:
        if not failures:
            play.nebula.no_signal = NO_SIGNAL[number % 2]
            play.choose_place(PLACES[number % 2])
            failures = failure_list(play, number % 2)
            number += 1
        quiet_time(play, min(every, end - time.perf_counter()), samples, folder)
        if time.perf_counter() < end:
            failure, *arguments = failures.pop(0)
            play.do(failure, *arguments)
    quiet_time(play, 30, samples, folder)
    play.name = "Memory of all the programs"
    if len(samples) > 1:
        first, last = samples[0]["memory_mb"], samples[-1]["memory_mb"]
        play.check(last < first * 1.5, f"{first:.0f} MB, then {last:.0f} MB", "+50%")


def quiet_time(play, length, samples, folder):
    play.nebula.start_again()
    play.name = "Between two failures"
    begin = since = before = time.perf_counter()
    clock_before = time.time()
    while (left := begin + length - time.perf_counter()) > 0:
        time.sleep(min(60, left))
        now, clock = time.perf_counter(), time.time()
        asleep = max(now - before, clock - clock_before) - 60
        if asleep > 30:
            play.check(False, f"{asleep:.0f} s", "0", "the computer slept")
        before, clock_before = time.perf_counter(), time.time()
        samples.append({"minute": round((time.perf_counter() - play.begin) / 60, 1),
                        "memory_mb": memory_mb([*guard_programs(), *app_programs()]),
                        "longest_gap": round(play.nebula.longest_gap, 3),
                        "longest_still": round(play.nebula.longest_still, 2)})
        with open(folder / "minutes.txt", "a", encoding="utf-8") as file:
            file.write(json.dumps(samples[-1]) + "\n")
    lines = [line for at, line in play.show.lines if at >= since
             and re.search(r"The app st|stuck|CANNOT|does not answer|sends \d+ lamps", line)]
    play.check(not lines, "; ".join(lines[:2]) or "nothing", "nothing", "stops")
    still = max(play.nebula.longest_still, time.perf_counter() - play.nebula.changes[-1])
    play.check(still <= FROZEN_S, f"{still:.1f} s", f"{FROZEN_S:.0f} s", "longest stand-still")
    play.check(play.nebula.longest_gap <= 1, f"{play.nebula.longest_gap:.2f} s", "1 s",
               "longest gap in the light")
    play.always()


# ---- the page -------------------------------------------------------------------------

def write_page(path, checks, title, songs):
    bad = [check for check in checks if not check.passed]
    rows = "".join(
        f"<tr><td>{c.when}<td class={'ok' if c.passed else 'bad'}>"
        f"{'✓ Pass' if c.passed else '✗ FAIL'}<td>{html.escape(c.name)}"
        f"<td>{html.escape(c.measured)}<td>{html.escape(c.limit)}</tr>"
        for c in [*bad, *(c for c in checks if c.passed)])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""<!DOCTYPE html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width"><title>{title}</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:32px auto;padding:0 16px;
background:#fff;color:#1a1a1a}}
.ok{{color:#0a6b2d;font-weight:600;white-space:nowrap}}.bad{{color:#b3261e;font-weight:700;white-space:nowrap}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:6px 10px;border-bottom:1px solid #ddd}}
</style><h1 class={'bad' if bad else 'ok'}>{title}: {len(checks) - len(bad)} of {len(checks)} checks pass</h1>
<p>{time.strftime('%d %B %Y, %H:%M')}, on {platform.system()} {platform.release()}, {songs} songs, with the
real app, Light Guard and a simulated NEBULA. No real lamp, controller or cable was used. What failed
comes first.</p>
<table><tr><th>Time<th>Result<th>Check<th>Measured<th>Limit</tr>{rows}</table></html>""",
                    encoding="utf-8")
    return not bad


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--hours", type=float, help="a long show instead of the failure evening")
    parser.add_argument("--every", type=float, default=FAILURE_EVERY_S,
                        help="with --hours: seconds between two failures")
    parser.add_argument("--only", default="", help="only the failures with this in their name")
    parser.add_argument("--songs", type=int, default=100)
    parser.add_argument("--results", type=Path, default=Path("rehearsal_result"))
    chosen = parser.parse_args()
    if programs("Main.py") or programs("-m", "light_guard"):
        sys.exit("The app or Light Guard is already running. Stop it first.")
    stay_awake()
    results = chosen.results.resolve()
    results.mkdir(parents=True, exist_ok=True)
    title = f"{chosen.hours:g}-hour show" if chosen.hours else "Failure evening"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place:
        folder, orders = Path(place) / "project", Path(place) / "orders"
        settings = copy_project(folder, orders)
        songs = write_songs(orders, chosen.songs)
        play = Rehearsal(folder, orders, settings)
        try:
            play.start()
            if chosen.hours:
                long_show(play, chosen.hours, results, chosen.every)
            else:
                failure_evening(play, chosen.only)
            play.name = "Ctrl+C"
            stopped = play.show.stop()
            left = [*guard_programs(), *app_programs()]
            dark = not play.nebula.lamps().any()
            play.check(stopped and not left and dark,
                       f"{len(left)} programs left, {'dark' if dark else 'LIT'}",
                       "all stopped, dark")
        except KeyboardInterrupt:
            print("Stopped by hand. The page shows what was done.")
        finally:
            play.show.stop()
            play.nebula.close()
            for name, file in (("vialactee.log", folder / "vialactee.log"),
                               ("app_output.txt", folder / "show_memory" / "app_output.txt"),
                               ("events.txt", orders / "events.txt")):
                if file.exists():
                    shutil.copy(file, results / name)
            with open(results / "light_guard.txt", "w", encoding="utf-8") as file:
                file.writelines(f"{at - play.begin:9.2f}  {line}\n" for at, line in play.show.lines)
            passed = write_page(results / "result.html", play.checks, title, songs)
    print(f"Result page: {results / 'result.html'}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
