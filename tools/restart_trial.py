"""Plays the agreed test of the automatic restart and writes one result page.

    python tools/restart_trial.py               (about 55 minutes)
    python tools/restart_trial.py --kills 2     (about 5 minutes)

It uses the real app, Light Guard and the fake controller. A song plays, but silently: the
copy of the app sends zeros to the speakers. It works on copies of the project. Only the one for part 3 has an effect that
never ends, because the app could draw it at any time.

1. The app is killed 20 times, with a pause between. Each time, the same show must be
   back in 10 s, alone.
2. Light Guard itself is killed and started again, as start_show.bat does.
3. An effect that never ends plays. The show must come back without it.
4. The app is killed 3 times close together. The lamps must stay on plain light until
   the restart key.
"""
import argparse
import base64
import collections
import html
import http.client
import json
import platform
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SONG = ROOT / "assets" / "musics" / "mp3_files" / "Palladium.mp3"
COPIED = ("Main.py", "app", "config", "connectors", "core", "hardware", "light_guard", "midi_out",
          "modes", "mood", "music", "tools", "transitions", "utils")
BACK_LIMIT_S = 10.0
PAUSE_S = 152           # two in 5 minutes at most: a third one would be "close together"
SAME_FOR_S = 3          # after the show is back and the lamps were watched; it stays 10 s
STUCK = "Stuck For The Test"
STUCK_EFFECT = '''
import time
from modes.Rainbow_mode import Rainbow_mode


class Stuck_mode(Rainbow_mode):
    """A rainbow that never ends its work after 3 seconds."""

    def run(self):
        self.first = getattr(self, "first", None) or time.monotonic()
        while time.monotonic() - self.first > 3:
            pass
        super().run()
'''

Check = collections.namedtuple("Check", "name passed measured limit")


def copy_project(folder):
    folder.mkdir()
    for name in COPIED:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, folder / name,
                            ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        else:
            shutil.copy(source, folder / name)
    make_silent(folder / "connectors" / "Local_AudioFile.py")


def make_silent(player):
    """The song still plays through the sound card at the same speed, but nobody hears it."""
    code = player.read_text(encoding="utf-8")
    line = "        self.speaker_sample_pos += frames\n"
    if code.count(line) != 1:
        sys.exit("The song player has changed: this test cannot make it silent.")
    player.write_text(code.replace(line, "        outdata.fill(0)\n" + line), encoding="utf-8")


def add_stuck_effect(folder):
    (folder / "modes" / "Stuck_mode.py").write_text(STUCK_EFFECT, encoding="utf-8")
    file = folder / "config" / "modes.json"
    modes = json.loads(file.read_text(encoding="utf-8"))
    modes["standard_modes"].append({**modes["standard_modes"][0], "name": STUCK,
                                    "module": "Stuck_mode", "class": "Stuck_mode"})
    file.write_text(json.dumps(modes), encoding="utf-8")


class Guard:
    """Light Guard with the app, and what it prints."""

    def __init__(self, folder, memory, *app_options):
        self._program = subprocess.Popen(
            [sys.executable, "-u", "-m", "light_guard", "--no-patch", "--profile", "full",
             "--memory",
             str(memory), "--app", "--song", str(SONG), "--loop", *app_options],
            cwd=folder, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT)
        self._memory = memory
        self._lines = queue.Queue()
        self.said = []
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        for line in self._program.stdout:
            self._lines.put(line.strip())
        self._lines.put(None)

    def wait_for(self, text, seconds):
        """Seconds until Light Guard prints a line with this text, or infinity."""
        begin = time.perf_counter()
        while (left := begin + seconds - time.perf_counter()) > 0:
            try:
                line = self._lines.get(timeout=left)
            except queue.Empty:
                break
            if line is None:
                sys.exit("Light Guard stopped:\n" + "\n".join(self.said))
            self.said.append(line)
            if text in line:
                return time.perf_counter() - begin
        return float("inf")

    def wait_for_the_show(self, seconds=BACK_LIMIT_S * 3):
        """Seconds until the pictures of a new app are on the lamps."""
        begin = time.perf_counter()
        if self.wait_for("The app is starting", seconds) > seconds:
            return float("inf")
        # The status is printed whole each time it changes, and "starting" is its last line.
        while (left := begin + seconds - time.perf_counter()) > 0:
            # Its first line always ends with the brightness: "SHOW, brightness 30%...".
            if self.wait_for(", brightness ", left) > left:
                break
            time.sleep(0.05)
            waiting = list(self._lines.queue)
            if "The app is starting." not in waiting:
                return time.perf_counter() - begin
        return float("inf")

    def press(self, key):
        self._program.stdin.write(key)
        self._program.stdin.flush()

    def kill(self):
        self._program.kill()
        self._program.wait()

    def stop(self):
        if self._program.poll() is None:
            self.press("\x03")
            try:
                self._program.wait(10)
            except subprocess.TimeoutExpired:
                self.kill()

    def show(self, newer_than=0.0):
        """What the app saved: the Storage Place and the effect of each segment."""
        file = self._memory / "show.json"
        end = time.perf_counter() + 5
        while file.stat().st_mtime <= newer_than and time.perf_counter() < end:
            time.sleep(0.05)
        return json.loads(file.read_text(encoding="utf-8"))


def app_programs():
    """The process numbers of the app started by the copy of the project."""
    if sys.platform == "win32":
        question = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' "
                    "-and $_.CommandLine -like '*Main.py*--show-memory*' } "
                    "| ForEach-Object { $_.ProcessId }")
        command = ["powershell", "-NoProfile", "-Command", question]
    else:
        command = ["pgrep", "-f", "Main.py --light-guard --show-memory"]
    answer = subprocess.run(command, capture_output=True, text=True).stdout.split()
    return [int(number) for number in answer]


def kill_app():
    """Kills only the app, not what it started: Light Guard has to do that."""
    programs = app_programs()
    begin = time.perf_counter()
    for number in programs:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/PID", str(number)], capture_output=True)
        else:
            subprocess.run(["kill", "-9", str(number)], capture_output=True)
    return begin


def lamps():
    line = http.client.HTTPConnection("127.0.0.1", 8017, timeout=5)
    try:
        line.request("GET", "/state")
        state = json.load(line.getresponse())
    finally:
        line.close()
    return state, np.concatenate([np.frombuffer(base64.b64decode(u["shown"]), np.uint8)
                                  for u in state["universes"]])


def lamps_move(seconds=3.0):
    _, before = lamps()
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        time.sleep(0.1)
        _, now = lamps()
        if not np.array_equal(before, now):
            return True
    return False


def same_show(before, after):
    return all(before[key] == after[key] for key in ("place", "locked", "effects"))


def stays_the_same(guard, before, moment):
    """If the show came back as it was, and is still so some seconds later."""
    if not same_show(before, guard.show(newer_than=moment)):
        return False
    time.sleep(SAME_FOR_S)
    return same_show(before, guard.show())


# ---- the four parts -----------------------------------------------------------------

def start_show(folder, memory, *options):
    guard = Guard(folder, memory, *options)
    if guard.wait_for_the_show(60) > 60:
        guard.kill()
        sys.exit("The app did not start:\n" + "\n".join(guard.said[-20:]))
    time.sleep(6)           # the app saves its show twice a second
    return guard


def kill_and_measure(guard):
    """Seconds until the show was back, and if it was the same one."""
    before, moment = guard.show(), time.time()
    begin = kill_app()
    guard.wait_for_the_show()
    back = time.perf_counter() - begin
    moving = lamps_move()
    return back if moving else float("inf"), stays_the_same(guard, before, moment)


def part_kills(guard, kills):
    times, same = [], 0
    for number in range(kills):
        back, was_same = kill_and_measure(guard)
        times.append(back)
        same += was_same
        print(f"  {number + 1} of {kills}: back in {back:.1f} s", flush=True)
        time.sleep(PAUSE_S)
    in_time = sum(seconds <= BACK_LIMIT_S for seconds in times)
    return [
        Check(f"App killed {kills} times: the show is back", in_time == kills,
              f"{in_time} of {kills}, slowest {max(times):.1f} s", f"all, in {BACK_LIMIT_S:.0f} s"),
        Check("Same Storage Place and same effects", same == kills, f"{same} of {kills}", "all"),
    ]


def part_guard(guard, folder, memory):
    guard.press("b")
    time.sleep(1)
    before, moment = guard.show(), time.time()
    begin = time.perf_counter()
    guard.kill()
    time.sleep(1)           # as start_show.bat
    left = app_programs()
    guard = Guard(folder, memory)
    guard.wait_for_the_show()
    back = time.perf_counter() - begin
    same = stays_the_same(guard, before, moment)
    dark = not lamps()[1].any()
    guard.press("b")
    time.sleep(4)
    good = back <= BACK_LIMIT_S and lamps_move() and same
    checks = [
        Check("Light Guard killed: the show is back", good, f"{back:.1f} s", "10 s"),
        Check("Light Guard killed: Blackout is remembered", dark, "yes" if dark else "NO", "yes"),
        Check("Light Guard killed: no app stays behind", not left,
              f"{len(left)} left", "0"),
    ]
    return guard, checks


def part_stuck(folder, memory):
    guard = start_guard_with_stuck_effect(folder, memory)
    seconds = guard.wait_for(f"The effect {STUCK} was stuck", 30)
    back = guard.wait_for_the_show() + 2        # it was stuck 2 s before it was noticed
    moving = lamps_move()
    time.sleep(10)
    show = guard.show()
    gone = STUCK not in show["effects"].values() and show["left_out"] == [STUCK]
    guard.wait_for("a second stop", 1)          # reads all that was printed
    calm = len({line for line in guard.said if "stuck" in line}) == 1
    guard.stop()
    return [
        Check("Effect that never ends: the show is back",
              seconds < 30 and moving and back <= BACK_LIMIT_S, f"{back:.1f} s", "10 s"),
        Check("Effect that never ends: it is left out", gone and calm,
              "yes" if gone and calm else "NO", "yes, and no second stop"),
    ]


def start_guard_with_stuck_effect(folder, memory):
    guard = Guard(folder, memory, "--mode", STUCK)
    guard.wait_for_the_show(60)
    return guard


def part_three(folder, memory, settings):
    guard = start_show(folder, memory)
    for _ in range(2):
        kill_and_measure(guard)
        time.sleep(3)
    kill_app()
    gave_up = guard.wait_for("THE APP DOES NOT RUN", 10) <= 10
    time.sleep(20)          # hold 2 s, fade 3 s, and enough time for a wrong restart
    plain = [int(value * settings["brightness"] / 100) for value in settings["plain_light"]]
    _, shown = lamps()
    is_plain = np.array_equal(shown[:510].reshape(-1, 3), np.tile(plain, (170, 1)))
    stays = is_plain and not lamps_move(5) and not app_programs()
    guard.press("r")
    back = guard.wait_for_the_show()
    moving = lamps_move()
    guard.stop()
    time.sleep(1)
    left = app_programs()
    return [
        Check("3 stops close together: plain light, no more start", gave_up and stays,
              "yes, still so after 20 s" if gave_up and stays else "NO", "yes"),
        Check("Restart key: the show is back", moving and back <= BACK_LIMIT_S,
              f"{back:.1f} s", "10 s"),
        Check("Ctrl+C: everything stops", not left, f"{len(left)} programs left", "0"),
    ]


# ---- the page -------------------------------------------------------------------------

def write_page(path, checks):
    passed = all(check.passed for check in checks)
    rows = "".join(
        f"<tr><td class={'ok' if c.passed else 'bad'}>{'✓ Pass' if c.passed else '✗ FAIL'}</td>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.measured)}</td>"
        f"<td>{html.escape(c.limit)}</td></tr>" for c in checks)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""<!DOCTYPE html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width"><title>Automatic restart: result</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:32px auto;padding:0 16px;
background:#fff;color:#1a1a1a}}
.ok{{color:#0a6b2d;font-weight:600;white-space:nowrap}}.bad{{color:#b3261e;font-weight:700;white-space:nowrap}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:7px 10px;border-bottom:1px solid #ddd}}
</style>
<h1 class={'ok' if passed else 'bad'}>Automatic restart: {'every check passes' if passed else 'NOT GREEN'}</h1>
<p>{time.strftime('%d %B %Y, %H:%M')}, on {platform.system()} {platform.release()}, with the real
app, Light Guard and the fake controller. No real lamp was used.</p>
<table><tr><th>Result<th>Check<th>Measured<th>Limit</tr>{rows}</table></html>""",
                    encoding="utf-8")
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kills", type=int, default=20)
    parser.add_argument("--page", type=Path, default=Path("restart_result.html"))
    chosen = parser.parse_args()
    settings = json.loads((ROOT / "config" / "light_guard.json").read_text(encoding="utf-8"))
    if not settings["controller_ip"].startswith("127."):
        sys.exit("config/light_guard.json names a real controller. This test is only for "
                 "the fake one, at 127.0.0.2.")
    if app_programs():
        sys.exit("The app is already running. Stop it first.")
    print(f"The test takes about {chosen.kills * (PAUSE_S + 8) // 60 + 3} minutes.", flush=True)
    controller = subprocess.Popen(
        [sys.executable, str(ROOT / "tools" / "fake_controller"), "--no-browser",
         "--universes", "1-9"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    guard = None
    checks = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place:
        folder, stuck_folder = Path(place) / "project", Path(place) / "stuck_project"
        copy_project(folder)
        copy_project(stuck_folder)
        add_stuck_effect(stuck_folder)
        memory = Path(place) / "memory"
        try:
            guard = start_show(folder, memory)
            checks += part_kills(guard, chosen.kills)
            guard, more = part_guard(guard, folder, memory)
            checks += more
            guard.stop()
            checks += part_stuck(stuck_folder, memory)
            checks += part_three(folder, memory, settings)
        finally:
            if guard:
                guard.stop()
            kill_app()
            controller.kill()
            controller.wait()
    for check in checks:
        print(f"{'PASS' if check.passed else 'FAIL'}  {check.name}: {check.measured} "
              f"(limit: {check.limit})")
    passed = write_page(chosen.page, checks)
    print(f"Result page: {chosen.page.resolve()}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
