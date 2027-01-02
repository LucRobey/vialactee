"""Tests the LED output of the Sound and lamps page, on the side of Light Guard, on simulated strips, and writes a result page.

    python tools/patch_trial.py         (about 1 minute, silent)

Light Guard and the fake controller run as real programs. This one plays the phone, the app
and the eyes of the person: it only knows what the simulated strips show.
"""
import argparse
import collections
import html
import http.client
import itertools
import json
import platform
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from simulated_strips import FIRST_UNIVERSES, FakeController, Strip

from light_guard.pictures import GUARD_ADDRESS, pack

SETTINGS = {**json.loads((ROOT / "config" / "light_guard.json").read_text(encoding="utf-8")),
            "controller_ip": "127.0.0.2", "page_port": 8021}
MOST = (785, 519)
LIMIT = 255 * SETTINGS["brightness_limit"] // 100
PICTURE = np.random.default_rng(1).integers(0, 256, sum(MOST) * 3, np.uint8)
SEEN_IN_S = 1.0         # a wish must be on the strips after this time

Check = collections.namedtuple("Check", "name passed measured limit")


class Guard:
    """Light Guard as a real program, and its page as a phone uses it."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.patch_file = self.folder / "patch.json"
        settings = self.folder / "light_guard.json"
        settings.write_text(json.dumps(SETTINGS), encoding="utf-8")
        self.program = subprocess.Popen(
            [sys.executable, "-u", "-m", "light_guard", "--profile", "full", "--settings",
             str(settings), "--memory", str(self.folder / "memory")], cwd=ROOT, text=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.said = ""
        while "PIN:" not in self.said:
            line = self.program.stdout.readline()
            if not line:
                sys.exit(self.said)
            self.said += line
        threading.Thread(target=self.program.stdout.read, daemon=True).start()
        pin = self.said.split("PIN:")[1].split()[0]
        self._cookie = self._call("/pin", {"pin": pin})[0].split(";")[0]

    def _call(self, path, body):
        line = http.client.HTTPConnection("127.0.0.1", SETTINGS["page_port"], timeout=10)
        try:
            line.request("POST", path, json.dumps(body), {
                "Content-Type": "application/json", "Cookie": getattr(self, "_cookie", "")})
            answer = line.getresponse()
            return answer.getheader("Set-Cookie"), json.load(answer)
        finally:
            line.close()

    def patch(self, action, **more):
        return self._call("/patch/do", {"action": action, **more})[1]

    def press(self, **wish):
        return self._call("/do", wish)[1]

    def kill(self):
        self.program.kill()
        self.program.wait()


class App(threading.Thread):
    """Plays one picture where every lamp has its own colour."""

    def __init__(self):
        super().__init__(daemon=True)
        self._stop_asked = threading.Event()

    def run(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            for number in itertools.count():
                for message in pack(1, number, PICTURE.tobytes()):
                    try:
                        sock.sendto(message, GUARD_ADDRESS)
                    except ConnectionError:     # Windows, while Light Guard is stopped
                        pass
                if self._stop_asked.wait(1 / 30):
                    return

    def stop(self):
        self._stop_asked.set()
        self.join()


def nebula(lamps, order="GRB", **changes):
    return {"controller": "nebula", "controller_ip": "127.0.0.2",
            "led": "sk6812w" if len(order) == 4 else "ws2812b", "lamps": list(lamps),
            "colour_order": order, "numbering": 0, "universes": None, **changes}


def look(controller, strips):
    """What the eyes see: for each strip, an array of lamps by red, green, blue, white."""
    universes = controller.universes()
    return [np.array(strip.colours(universes), int).reshape(-1, 4) for strip in strips]


def wait_for(controller, strips, right):
    """True as soon as the strips look right, False if it takes too long."""
    end = time.perf_counter() + SEEN_IN_S
    while time.perf_counter() < end:
        if right(look(controller, strips)):
            return True
        time.sleep(0.01)
    return False


def one_colour(seen):
    """The letter of the only colour of every lamp, or None."""
    lamps = np.concatenate(seen)
    lit = [letter for letter, values in zip("RGBW", lamps.T) if values.any()]
    return lit[0] if len(lit) == 1 and lamps.max(axis=1).all() else None


def is_show(seen):
    """Lamp number n of each output shows lamp number n of the app, at the brightness limit."""
    outputs = np.split(PICTURE.reshape(-1, 3), [MOST[0]])
    share = np.float32(SETTINGS["brightness"] / 100)
    for lamps, picture in zip(seen, outputs):
        wanted = (picture[:len(lamps)] * share).astype(np.uint8).astype(int)
        shown = lamps[:, :3] + lamps[:, 3:]
        if np.abs(shown - wanted).max(initial=0) > 1:
            return False
    return True


# ---- the tests ---------------------------------------------------------------

def every_colour_order(guard, controller, letters):
    """Begin with the usual order of these LEDs, and answer what the strips show."""
    found = 0
    orders = list(map("".join, itertools.permutations(letters)))
    start = "GRBW" if len(letters) == 4 else "GRB"
    for order in orders:
        strips = [Strip(first, lamps, order) for first, lamps in zip(FIRST_UNIVERSES, (20, 10))]
        patch = nebula((20, 10), start)
        answers = ""
        last = None
        for letter in start:
            guard.patch("try", patch=patch, show=letter)
            end = time.perf_counter() + SEEN_IN_S
            while time.perf_counter() < end:
                now = one_colour(look(controller, strips))
                if now and now != last:
                    answers += now
                    last = now
                    break
        patch = guard.patch("colours", patch=patch, seen=answers).get("patch")
        # The proof is the next step: green first, red last.
        found += bool(patch and patch["colour_order"] == order
                      and not guard.patch("try", patch=patch, show=0)["why_not"]
                      and wait_for(controller, strips, ends_are_right))
    name = f"Colour order found, {letters}"
    return [Check(name, found == len(orders), f"{found} of {len(orders)}", "all")]


def ends_are_right(seen):
    first, last = seen[0][0], seen[0][-1]
    return (first[1] and not first[[0, 2, 3]].any() and last[0] and not last[1:].any()
            and np.count_nonzero(np.concatenate(seen).any(axis=1)) == 2)


def lengths(guard, controller):
    checks = []
    for lamps in ((1, 1), (170, 1), (171, 340), (680, 519), (785, 519), (300, 0), (3, 2)):
        answer = guard.patch("look", patch=nebula(lamps))
        firsts = {row["output"]: row["first"] for row in answer["table"]}
        most = max(row["last"] - row["first"] + 1 for row in answer["table"])
        usual = most > 4 or all(firsts[n] == FIRST_UNIVERSES[n - 1] for n in firsts)
        strips = [Strip(firsts.get(output, 1), count, "GRB", 6)
                  for output, count in enumerate(lamps, 1)]
        kept = guard.patch("keep", patch=nebula(lamps))["why_not"]
        shown = wait_for(controller, strips, is_show)
        # Longer strips on the same outputs: what comes after the last lamp must be dark.
        longer = [Strip(first, 680 if most <= 4 else 1020, "GRB", 6)
                  for first in (FIRST_UNIVERSES if most <= 4 else (0, 6))]
        rest = wait_for(controller, longer, lambda seen: not any(
            strip[count:].any() for strip, count in zip(seen, lamps)))
        checks.append(Check(
            f"{lamps[0]} and {lamps[1]} LEDs: right light, in the right place",
            usual and not kept and shown and rest,
            kept or f"universes from {' and '.join(map(str, firsts.values()))}, "
                    f"{'right' if shown else 'WRONG'} light, "
                    f"{'dark' if rest else 'NOT dark'} after the last LED",
            "each LED as in the show"))
    return checks


WRONG = {
    "too many LEDs": nebula((786, 0)), "no LEDs": nebula((0, 0)),
    "LEDs below 0": nebula((-1, 5)), "text as a number": nebula(("180", 0)),
    "a wrong address": nebula((5, 5), controller_ip="192.168.1"),
    "the address of everyone": nebula((5, 5), controller_ip="255.255.255.255"),
    "a wrong colour order": nebula((5, 5), "RRB"),
    "white for LEDs without white": nebula((5, 5), "GRBW", led="ws2812b"),
    "an unknown controller": nebula((5, 5), controller="x"),
    "two outputs on one universe": nebula((400, 5), universes=[1, 2]),
    "an output that is not there": nebula((5, 5), controller="eurolite"),
    "too long for the controller": nebula((785, 0), controller="eurolite"),
    "nothing": None, "a list": [], "something missing": {"controller": "nebula"},
}


def wrong_values(guard, controller):
    lamps = (150, 60)
    strips = [Strip(first, count, "GRB") for first, count in zip(FIRST_UNIVERSES, lamps)]
    guard.patch("keep", patch=nebula(lamps))
    ready = wait_for(controller, strips, is_show)
    saved = guard.patch_file.read_bytes()
    wrong = []
    for name, patch in WRONG.items():
        for action in ("try", "keep"):
            answer = guard.patch(action, patch=patch, show="R")
            if (not answer["why_not"] or answer["state"]["trying"]
                    or not is_show(look(controller, strips))):
                wrong.append(f"{name} ({action})")
    same = guard.patch_file.read_bytes() == saved
    return [Check("Wrong values are refused, and the show goes on", ready and not wrong and same,
                  f"{len(WRONG) - len({w.split(' (')[0] for w in wrong})} of {len(WRONG)} refused"
                  f"{': not ' + ', '.join(wrong) if wrong else ''}, saved patch "
                  f"{'unchanged' if same else 'CHANGED'}", "all, unchanged")]


def limits_during_the_check(guard, controller):
    lamps = (680, 519)       # more than a quarter of what the fake controller counts
    patch = nebula(lamps)
    strips = [Strip(first, count, "GRB") for first, count in zip(FIRST_UNIVERSES, lamps)]
    guard.patch("try", patch=patch, show="R")
    guard.press(master=100)
    red = wait_for(controller, strips, lambda seen: one_colour(seen) == "R")
    brightest = max(lamp.max() for lamp in look(controller, strips))
    guard.press(blackout=True)
    dark = wait_for(controller, strips, lambda seen: not any(s.any() for s in seen))
    guard.patch("try", patch=patch, show="G")
    time.sleep(0.3)
    stays = not any(strip.any() for strip in look(controller, strips))
    guard.press(blackout=False)
    time.sleep(1.2)
    # A person who presses as fast as possible, on colours, settings and Blackout.
    end = time.perf_counter() + 8
    most = 0
    for step in itertools.count():
        if time.perf_counter() > end:
            break
        guard.patch("try", patch=patch, show="RGB"[step % 3] if step % 5 else 0)
        guard.press(blackout=step % 4 == 0)
        time.sleep(0.03)
        if step % 60 == 59:
            guard.patch("try", patch=nebula(lamps, "RGB" if step % 120 == 59 else "GRB"),
                        show="B")
        most = max(most, controller.state()["flashes"])
    guard.press(blackout=False)
    guard.patch("cancel")
    time.sleep(1.2)             # the flash limit first waits until its second has passed
    saved = json.loads(guard.patch_file.read_text(encoding="utf-8"))["lamps"]
    shorter = [Strip(first, count, "GRB") for first, count in zip(FIRST_UNIVERSES, saved)]
    back = wait_for(controller, shorter, is_show) and not any(
        strip[count:].any() for strip, count in zip(look(controller, strips), saved))
    return [
        Check("Brightness limit during the check", red and brightest <= LIMIT,
              f"brightest value {brightest}", f"{LIMIT} (30%)"),
        Check("Blackout during the check", dark and stays,
              "dark, and dark when the step changes" if dark and stays else "NOT dark", "dark"),
        Check("Flash limit during the check", 1 <= most <= 3, f"at most {most} per second", "1 to 3 seen"),
        Check("Stop the check: the old patch and the show come back", back,
              "yes" if back else "NO", "yes"),
    ]


def restarts(guard, controller, folder):
    lamps = (150, 60)
    strips = [Strip(first, count, "GRB") for first, count in zip(FIRST_UNIVERSES, lamps)]
    guard.patch("try", patch=nebula((90, 0), "RGB"), show="R")
    guard.kill()
    guard = Guard(folder)
    time.sleep(1.2)             # the show comes back softly
    same = wait_for(controller, strips, is_show)
    guard.kill()
    guard.patch_file.write_text('{"controller": "neb', encoding="utf-8")
    guard = Guard(folder)
    said = "THE PATCH IS NOT USED" in guard.said
    repaired = not guard.patch("keep", patch=nebula(lamps))["why_not"]
    time.sleep(1.2)
    repaired = repaired and wait_for(controller, strips, is_show)
    return guard, [
        Check("Light Guard killed during a check: the saved patch comes back", same,
              "yes" if same else "NO", "yes"),
        Check("A broken patch file: Light Guard starts, says it, and the page repairs it",
              said and repaired, "yes" if said and repaired else "NO", "yes"),
    ]


def messages(controller):
    state = controller.state()
    bad = [note["text"] for note in state["refusals"]]
    return Check("Messages, over the whole test", state["refused"] == 0,
                 f"{state['accepted']:,} accepted, {state['refused']} refused"
                 f"{': ' + '; '.join(bad) if bad else ''}", "0 refused")


def write_page(path, checks):
    passed = all(check.passed for check in checks)
    rows = "".join(
        f"<tr><td class={'ok' if c.passed else 'bad'}>{'✓ Pass' if c.passed else '✗ FAIL'}</td>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.measured)}</td>"
        f"<td>{html.escape(c.limit)}</td></tr>" for c in checks)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""<!DOCTYPE html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width"><title>LED output: result</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:32px auto;padding:0 16px;
background:#fff;color:#1a1a1a}}
.ok{{color:#0a6b2d;font-weight:600;white-space:nowrap}}.bad{{color:#b3261e;font-weight:700;white-space:nowrap}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:7px 10px;border-bottom:1px solid #ddd}}
</style>
<h1 class={'ok' if passed else 'bad'}>LED output: {'every check passes' if passed else 'NOT GREEN'}</h1>
<p>{time.strftime('%d %B %Y, %H:%M')}, on {platform.system()} {platform.release()}, with simulated
strips. <b>No real lamp or NEBULA was used.</b></p>
<table><tr><th>Result<th>Check<th>Measured<th>Limit</tr>{rows}</table></html>""",
                    encoding="utf-8")
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--page", type=Path, default=Path("patch_result.html"))
    chosen = parser.parse_args()
    print("The test takes about 1 minute.", flush=True)
    checks = []
    app = App()
    app.start()
    for letters in ("RGBW", "RGB"):
        # More universes than a NEBULA at first: the settings before the patch use 1 to 9.
        controller = FakeController(len(letters), "0-12")
        guard = None
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            try:
                guard = Guard(folder)
                checks += every_colour_order(guard, controller, letters)
                if letters == "RGB":
                    checks += lengths(guard, controller)
                    checks += wrong_values(guard, controller)
                    checks += limits_during_the_check(guard, controller)
                    guard, more = restarts(guard, controller, folder)
                    checks += more
                checks.append(messages(controller))
            finally:
                if guard:
                    guard.kill()
                controller.stop()
    app.stop()
    for check in checks:
        print(f"{'PASS' if check.passed else 'FAIL'}  {check.name}: {check.measured} "
              f"(limit: {check.limit})")
    passed = write_page(chosen.page, checks)
    print(f"Result page: {chosen.page.resolve()}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
