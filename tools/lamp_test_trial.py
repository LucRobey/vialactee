"""Plays the lamp test of Light Guard on the fake controller and writes one result page.

    python tools/lamp_test_trial.py                 (30 minutes)
    python tools/lamp_test_trial.py --minutes 6     (the shortest)

Red, green, blue, then one light that walks along all the lamps of the chandelier,
again and again. More than 15 times per second, it asks the fake controller what every
lamp shows, and compares it with what should be there at that moment. Before that,
it does the same in 1 minute with a strip of 180 RGBW lamps, another colour order
and ArtSync.
"""
import argparse
import base64
import collections
import html
import http.client
import json
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from light_guard.lamp_test import COLOUR_S, COLOURS, LAMPS_PER_SECOND
from light_guard.settings import FILE, read_settings, strip_sizes

FREEZE_LIMIT_S = 0.2
SPARE_STRIP = {"connected_lamps": [180], "colour_order": "GRBW", "sync_to": "127.0.0.2"}

Check = collections.namedtuple("Check", "name passed measured limit")


def start(*arguments):
    return subprocess.Popen([sys.executable, *map(str, arguments)], cwd=ROOT, text=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)


class FakeController:
    def __init__(self):
        self._line = http.client.HTTPConnection("127.0.0.1", 8017, timeout=5)

    def state(self):
        self._line.request("GET", "/state")
        return json.load(self._line.getresponse())

    def wait_until_ready(self, program):
        for _ in range(50):
            try:
                return self.state()
            except OSError:
                self._line.close()
                if program.poll() is not None:
                    sys.exit(program.stdout.read())
                time.sleep(0.2)
        sys.exit("The fake controller does not answer.")


def lamps_shown(state, outputs, colour_order):
    """Red, green, blue (and white) of every lamp, in the order of the chandelier."""
    channels = len(colour_order)
    universes = iter(state["universes"])
    lamps = []
    for output in outputs:
        for first in range(0, output, 512 // channels):
            size = min(512 // channels, output - first) * channels
            shown = np.frombuffer(base64.b64decode(next(universes)["shown"]), np.uint8)
            lamps.append(np.resize(shown[:size], size).reshape(-1, channels))
    letters = [colour_order.index(letter) for letter in sorted(colour_order, key="RGBW".index)]
    return np.concatenate(lamps)[:, letters]


def what_is_shown(lamps):
    """"red", "green", "blue", the number of the only lamp that is on, or None."""
    lit = np.flatnonzero(lamps.any(axis=1))
    if len(lit) == 1:
        lamp = lamps[lit[0]]
        white = lamp[3] and not lamp[:3].any() if len(lamp) == 4 else lamp.min() == lamp.max()
        return int(lit[0]) if white else None
    if len(lit) == len(lamps):
        for number, colour in enumerate(COLOURS):
            others = np.delete(lamps, number, axis=1)
            if lamps[:, number].all() and not others.any():
                return colour
    return None


def lateness(shown, elapsed, lamps):
    """Seconds between this moment and the nearest one when `shown` was due."""
    colours_s = COLOUR_S * len(COLOURS)
    cycle = colours_s + lamps / LAMPS_PER_SECOND
    if isinstance(shown, str):
        begin = COLOURS.index(shown) * COLOUR_S
        end = begin + COLOUR_S
    else:
        begin = colours_s + shown / LAMPS_PER_SECOND
        end = begin + 1 / LAMPS_PER_SECOND
    after_begin = (elapsed - begin) % cycle
    if after_begin <= end - begin:
        return 0.0
    return min(after_begin - (end - begin), cycle - after_begin)


def watch(seconds, changes):
    """Plays the lamp test with these settings. Returns the measures."""
    settings = {**json.loads(FILE.read_text(encoding="utf-8")), **changes}
    outputs = strip_sizes("full")
    if settings["connected_lamps"] != "all":
        outputs = settings["connected_lamps"]
    order = settings["colour_order"]
    universes = sum(-(-output // (512 // len(order))) for output in outputs)
    first = settings["first_universe"]
    lamps = sum(outputs)
    programs = []
    controller = FakeController()
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "settings.json"
        file.write_text(json.dumps(settings), encoding="utf-8")
        try:
            programs.append(start("tools/fake_controller", "--no-browser", "--listen",
                                  settings["controller_ip"], "--channels", len(order),
                                  "--universes", f"{first}-{first + universes - 1}"))
            controller.wait_until_ready(programs[0])
            guard = start("-m", "light_guard", "--profile", "full", "--settings", file)
            programs.append(guard)
            time.sleep(1.5)
            if guard.poll() is not None:
                sys.exit(guard.stdout.read())
            return play(guard, controller, seconds, lamps, outputs, order)
        finally:
            for program in reversed(programs):
                program.kill()
                program.wait()


def play(guard, controller, seconds, lamps, outputs, order):
    guard.stdin.write("t")
    guard.stdin.flush()
    begin = None
    seen = set()
    wrong = wrong_in_a_row = looks = 0
    latest = 0.0
    end = time.perf_counter() + seconds
    while (now := time.perf_counter()) < end:
        state = controller.state()
        shown = what_is_shown(lamps_shown(state, outputs, order))
        if begin is None:
            if shown == "red":
                begin = now
            continue
        looks += 1
        if shown is None:
            # One look can fall between two messages of the same picture. Two cannot.
            wrong_in_a_row += 1
            wrong += wrong_in_a_row == 2
        else:
            wrong_in_a_row = 0
            seen.add(shown)
            latest = max(latest, lateness(shown, now - begin, lamps))
        time.sleep(0.002)
    return {"lamps": lamps, "looks": looks, "seen": seen, "wrong": wrong,
            "latest": latest, "state": state, "seconds": seconds}


def checks_of(name, measures):
    state = measures["state"]
    lamps = measures["lamps"]
    colours = [colour for colour in COLOURS if colour in measures["seen"]]
    alone = len(measures["seen"]) - len(colours)
    silence = max(universe["longest_silence"] for universe in state["universes"])
    return [
        Check(f"{name}: red, green, blue", len(colours) == 3 and not measures["wrong"],
              f"{', '.join(colours) or 'none'}, {measures['wrong']} wrong pictures "
              f"in {measures['looks']:,} looks", "all three, 0 wrong"),
        Check(f"{name}: each lamp seen on alone, in its place", alone == lamps,
              f"{alone:,} of {lamps:,}", "all"),
        Check(f"{name}: no freeze", measures["latest"] <= FREEZE_LIMIT_S,
              f"never more than {measures['latest']:.3f} s late in "
              f"{measures['seconds'] / 60:g} min", f"{FREEZE_LIMIT_S} s"),
        Check(f"{name}: longest silence", silence <= FREEZE_LIMIT_S,
              f"{silence:.2f} s", f"{FREEZE_LIMIT_S} s"),
        Check(f"{name}: messages", state["accepted"] > 0
              and state["refused"] == state["remarks"] == state["lost"] == 0,
              f"{state['accepted']:,} accepted, {state['refused']} refused, "
              f"{state['remarks']} remarks, {state['lost']} lost",
              "0 refused, 0 remarks, 0 lost"),
    ]


def write_page(path, checks):
    passed = all(check.passed for check in checks)
    rows = "".join(
        f"<tr><td class={'ok' if c.passed else 'bad'}>{'✓ Pass' if c.passed else '✗ FAIL'}</td>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.measured)}</td>"
        f"<td>{html.escape(c.limit)}</td></tr>" for c in checks)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""<!DOCTYPE html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width"><title>Real lamps: result</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:32px auto;padding:0 16px;
background:#fff;color:#1a1a1a}}
.ok{{color:#0a6b2d;font-weight:600;white-space:nowrap}}.bad{{color:#b3261e;font-weight:700;white-space:nowrap}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:7px 10px;border-bottom:1px solid #ddd}}
</style>
<h1 class={'ok' if passed else 'bad'}>Real lamps by Art-Net: {'every check passes' if passed else 'NOT GREEN'}</h1>
<p>{time.strftime('%d %B %Y, %H:%M')}, on {platform.system()} {platform.release()}, with the fake
controller. <b>No real lamp was used:</b> the same test still has to pass on a real strip.</p>
<table><tr><th>Result<th>Check<th>Measured<th>Limit</tr>{rows}</table></html>""",
                    encoding="utf-8")
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--minutes", type=float, default=30)
    parser.add_argument("--page", type=Path, default=Path("lamp_test_result.html"))
    chosen = parser.parse_args()
    if not read_settings().controller_ip.startswith("127."):
        sys.exit("config/light_guard.json names a real controller. This test is only for "
                 "the fake one, at 127.0.0.2.")
    # Several full walks: one look can miss a lamp, which is only on for 0.05 s.
    seconds = max(360, chosen.minutes * 60)
    print(f"The test takes about {seconds / 60 + 1.2:.0f} minutes.", flush=True)
    checks = checks_of("Strip of 180 RGBW lamps", watch(60, SPARE_STRIP))
    checks += checks_of("Whole chandelier", watch(seconds, {}))
    for check in checks:
        print(f"{'PASS' if check.passed else 'FAIL'}  {check.name}: {check.measured} "
              f"(limit: {check.limit})")
    passed = write_page(chosen.page, checks)
    print(f"Result page: {chosen.page.resolve()}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
