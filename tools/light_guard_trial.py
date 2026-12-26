"""Plays the agreed test of Light Guard and writes one result page.

    python tools/light_guard_trial.py

It starts the fake controller, Light Guard and a small app that plays a rainbow
through the same road as the real app. It presses Blackout 10 times, 5 of them
with a stuck app, then kills the app. The fake controller writes down every
message it accepts, and the results are measured on what it wrote.
"""
import argparse
import base64
import collections
import csv
import html
import io
import json
import os
import platform
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from light_guard import artnet
from light_guard.settings import read_settings, strip_sizes

STATE = "http://127.0.0.1:8017/state"
BLACKOUT_LIMIT_S = 0.1
GAP_LIMIT_S = 0.2
AFTER_DEATH_S = 7

Check = collections.namedtuple("Check", "name passed measured limit")


# ---- the small app -----------------------------------------------------------

def play_app(white):
    """A rainbow at 30 pictures per second. "s" makes it stuck, "g" lets it go on."""
    import colorsys

    import hardware.HardwareFactory as HardwareFactory

    os.environ["SDL_VIDEODRIVER"] = "dummy"     # no control panel
    infos = {"hardware_profile": "full"}
    HardwareFactory.use_light_guard(infos)
    strips = HardwareFactory.create_hardware(infos)
    go = threading.Event()
    go.set()

    def listen():
        while letter := sys.stdin.read(1):
            go.set() if letter == "g" else go.clear()

    threading.Thread(target=listen, daemon=True).start()
    rainbow = (np.array([colorsys.hsv_to_rgb(i / 300, 1, 1) for i in range(300)])
               * 255).astype(np.uint8)
    step = 0
    while True:
        go.wait()
        first = 0
        for strip in strips:
            lamps = (np.arange(first, first + len(strip)) // 3 + step) % 300
            strip[:] = 255 if white else rainbow[lamps]
            first += len(strip)
        for strip in strips:
            strip.show()
        step += 1
        time.sleep(1 / 30)


# ---- the test ----------------------------------------------------------------

def start(*arguments):
    return subprocess.Popen([sys.executable, *map(str, arguments)], cwd=ROOT, text=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)


def press(program, key):
    program.stdin.write(key)
    program.stdin.flush()
    return time.perf_counter()


def controller_state():
    with urllib.request.urlopen(STATE, timeout=5) as answer:
        return json.load(answer)


def play(record, programs):
    """Does everything by the clock. Returns when it did what."""
    app_command = (Path(__file__), "--as-app")
    settings, universes = lamp_addresses()
    controller = start("tools/fake_controller", "--no-browser", "--record", record,
                       "--listen", settings.controller_ip,
                       "--universes", f"{universes[0][0]}-{universes[-1][0]}")
    programs.append(controller)
    for _ in range(50):
        try:
            controller_state()
            break
        except OSError:
            if controller.poll() is not None:
                sys.exit(controller.stdout.read())
            time.sleep(0.2)

    times = {}
    guard = start("-m", "light_guard", "--no-patch", "--profile", "full")
    programs.append(guard)
    time.sleep(1.5)
    if guard.poll() is not None:
        sys.exit(guard.stdout.read())
    app = start(*app_command)
    programs.append(app)
    time.sleep(3)

    second_guard = start("-m", "light_guard", "--no-patch", "--profile", "full")
    times["second_guard_said"] = second_guard.communicate(timeout=10)[0].strip()
    times["second_guard_code"] = second_guard.returncode
    times["second_app"] = time.perf_counter()
    second_app = start(*app_command, "--white")
    programs.append(second_app)
    time.sleep(3)
    second_app.kill()
    times["second_app_end"] = time.perf_counter()

    def blackouts():
        rounds = []
        for i in range(5):
            on = press(guard, "b")
            time.sleep(0.6 + i * 0.005)     # not always the same moment of its clock
            rounds.append((on, press(guard, "b")))
            time.sleep(0.6)
        return rounds

    times["blackouts"] = blackouts()
    times["stuck"] = press(app, "s")
    time.sleep(0.3)
    times["blackouts_stuck"] = blackouts()
    press(app, "g")
    time.sleep(3)

    app.kill()
    times["death"] = time.perf_counter()
    time.sleep(AFTER_DEATH_S)
    times["back"] = time.perf_counter()
    app = start(*app_command)
    programs.append(app)
    time.sleep(4)
    times["end"] = time.perf_counter()
    times["state"] = controller_state()
    return times


def lamp_addresses():
    settings = read_settings()
    return settings, artnet.patch(strip_sizes("full"), settings.first_universe)


# ---- the measures ------------------------------------------------------------

def read_record(record, addresses):
    """For each universe: the moments, and the lamps at each moment."""
    rows = collections.defaultdict(list)
    with open(record, newline="") as file:
        for row in csv.DictReader(file):
            rows[int(row["universe"])].append((float(row["time"]), row["values"]))
    seen = {}
    for universe, start_byte, end in addresses:
        moments, values = zip(*rows[universe])
        lamps = np.array([np.frombuffer(bytes.fromhex(v), np.uint8)[:end - start_byte]
                          for v in values])
        seen[universe] = (np.array(moments), lamps)
    return seen


def lamps_at(seen, moment):
    return np.concatenate([lamps[max(0, np.searchsorted(moments, moment) - 1)]
                           for moments, lamps in seen.values()])


def blackout_delay(seen, on, off):
    """Seconds until every lamp is at zero, and stays there until the key again."""
    slowest = 0.0
    for moments, lamps in seen.values():
        inside = (moments > on) & (moments < off)
        lit = np.flatnonzero(lamps[inside].any(axis=1))
        next_dark = lit[-1] + 1 if len(lit) else 0
        if next_dark >= inside.sum():
            return float("inf")
        slowest = max(slowest, moments[inside][next_dark] - on)
    return slowest


def longest_gap(seen, start_time, end):
    gaps = []
    for moments, _ in seen.values():
        inside = moments[(moments > start_time) & (moments < end)]
        gaps.append(np.diff(np.concatenate([[start_time], inside, [end]])).max())
    return max(gaps)


def measure(times, seen, settings):
    state = times["state"]
    death = times["death"]
    delays = [blackout_delay(seen, *r) for r in times["blackouts"]]
    stuck = [blackout_delay(seen, *r) for r in times["blackouts_stuck"]]
    gap = longest_gap(seen, death - 1, times["back"])

    plain = (np.tile(settings.plain_light, len(lamps_at(seen, death)) // 3)
             * (settings.brightness / 100)).astype(np.uint8)
    after = np.arange(death + 0.1, times["back"], 0.025)
    pictures = np.array([lamps_at(seen, moment) for moment in after])
    same = (pictures == pictures[0]).all(axis=1)
    held = after[np.argmin(same)] - death if not same.all() else float("inf")
    is_plain = (pictures == plain).all(axis=1)
    plain_after = after[np.argmax(is_plain)] - death if is_plain[-1] else float("inf")
    darkest = pictures.reshape(len(after), -1, 3).max(axis=2).min()

    brightest = max(int(lamps.max()) for _, lamps in seen.values())
    allowed = int(255 * settings.brightness_limit / 100)
    second = np.arange(times["second_app"], times["second_app_end"], 0.025)
    # A rainbow lamp always has one colour at zero. A white one never does.
    white = any(lamps_at(seen, m).reshape(-1, 3).min(axis=1).any() for m in second)
    is_back = lamps_at(seen, times["end"]).reshape(-1, 3).min(axis=1).max() == 0

    return [
        Check("Blackout: everything at zero", max(delays) <= BLACKOUT_LIMIT_S,
              f"{max(delays):.3f} s at worst, {len(delays)} times", "0.1 s"),
        Check("Blackout with a stuck app", max(stuck) <= BLACKOUT_LIMIT_S,
              f"{max(stuck):.3f} s at worst, {len(stuck)} times", "0.1 s"),
        Check("App killed: longest gap in the light", gap <= GAP_LIMIT_S,
              f"{gap:.3f} s", "0.2 s"),
        Check("App killed: the last picture is held", 1.9 <= held <= 2.2,
              f"{held:.1f} s", "2 s"),
        Check("App killed: plain light reached", 4.5 <= plain_after <= 5.5,
              f"after {plain_after:.1f} s, and no lamp went dark" if darkest
              else f"after {plain_after:.1f} s, BUT A LAMP WENT DARK", "about 5 s"),
        Check("App started again: the show is back", is_back,
              "yes" if is_back else "no", "alone, no key"),
        Check("Brightest value ever sent", brightest <= allowed,
              f"{brightest} of 255", f"{allowed} ({settings.brightness_limit}%)"),
        Check("Messages judged by the fake controller",
              state["accepted"] > 0 and state["refused"] == state["remarks"] == 0,
              f"{state['accepted']:,} accepted, {state['refused']} refused, "
              f"{state['remarks']} remarks", "0 refused, 0 remarks"),
        Check("A second app", not white, "refused" if not white else "SHOWN", "refused"),
        Check("A second Light Guard",
              times["second_guard_code"] != 0 and "already running" in times["second_guard_said"],
              "refused" if times["second_guard_code"] else "STARTED", "refused"),
    ]


# ---- the page ----------------------------------------------------------------

def film(seen, begin, end, settings, width=1000):
    """The lamps from left to right in time, as they were sent, made brighter to print."""
    from PIL import Image
    columns = [lamps_at(seen, m).reshape(-1, 3) for m in np.linspace(begin, end, width)]
    pixels = np.stack(columns, axis=1).astype(float) * 100 / settings.brightness_limit
    image = Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8)).resize((width, 220))
    file = io.BytesIO()
    image.save(file, "PNG")
    return base64.b64encode(file.getvalue()).decode()


def figure(title, seen, begin, end, events, settings):
    marks = "".join(
        f'<span style="left:{(at - begin) / (end - begin) * 100:.2f}%">{html.escape(text)}</span>'
        for at, text in events)
    return (f"<h2>{title}</h2><div class=film><img alt='{html.escape(title)}' "
            f"src='data:image/png;base64,{film(seen, begin, end, settings)}'>"
            f"<div class=marks>{marks}</div></div>")


def write_page(path, checks, times, seen, settings):
    passed = all(check.passed for check in checks)
    rows = "".join(
        f"<tr><td class={'ok' if c.passed else 'bad'}>{'✓ Pass' if c.passed else '✗ FAIL'}</td>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.measured)}</td>"
        f"<td>{html.escape(c.limit)}</td></tr>" for c in checks)
    death, stuck = times["death"], times["stuck"]
    on, off = times["blackouts_stuck"][0]
    second_on, second_off = times["blackouts_stuck"][1]
    films = (
        figure("The app is killed", seen, death - 2, times["end"],
               [(death, "killed"), (death + 2, "fade starts"), (death + 5, "plain light"),
                (times["back"], "app started again")], settings)
        + figure("Blackout with a stuck app", seen, stuck - 1, second_off + 0.6,
                 [(stuck, "stuck"), (on, "Blackout"), (off, "off"),
                  (second_on, "Blackout"), (second_off, "off")], settings))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""<!DOCTYPE html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width"><title>Light Guard: result</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:32px auto;padding:0 16px;
background:#fff;color:#1a1a1a}}
.ok{{color:#0a6b2d;font-weight:600;white-space:nowrap}}.bad{{color:#b3261e;font-weight:700;white-space:nowrap}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:7px 10px;border-bottom:1px solid #ddd}}
h2{{margin:36px 0 8px;font-size:19px}}.film img{{width:100%;display:block}}
.marks{{position:relative;height:30px;font-size:13px}}
.marks span{{position:absolute;top:0;border-left:2px solid #1a1a1a;padding:4px 0 0 5px;line-height:1.2}}
.note{{color:#555;font-size:14px}}</style>
<h1 class={'ok' if passed else 'bad'}>Light Guard: {'every check passes' if passed else 'NOT GREEN'}</h1>
<p>{time.strftime('%d %B %Y, %H:%M')}, on {platform.system()} {platform.release()}, with the fake
controller and a small test app. No real lamp was used.</p>
<table><tr><th>Result<th>Check<th>Measured<th>Limit</tr>{rows}</table>{films}
<p class=note>In the pictures, time goes from left to right and each line is one part of the lamps.
Colours are the ones sent, made brighter to be visible here.</p></html>""", encoding="utf-8")
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--page", type=Path, default=Path("light_guard_result.html"))
    parser.add_argument("--as-app", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--white", action="store_true", help=argparse.SUPPRESS)
    chosen = parser.parse_args()
    if chosen.as_app:
        play_app(chosen.white)
        return

    settings, addresses = lamp_addresses()
    if not settings.controller_ip.startswith("127."):
        sys.exit("config/light_guard.json names a real controller. This test is only for "
                 "the fake one, at 127.0.0.2.")
    programs = []
    with tempfile.TemporaryDirectory() as folder:
        record = Path(folder) / "record.csv"
        print("The test takes about 45 seconds.", flush=True)
        try:
            times = play(record, programs)
        finally:
            for program in reversed(programs):
                program.kill()
                program.wait()
        seen = read_record(record, addresses)
    checks = measure(times, seen, settings)
    for check in checks:
        print(f"{'PASS' if check.passed else 'FAIL'}  {check.name}: {check.measured} "
              f"(limit: {check.limit})")
    passed = write_page(chosen.page, checks, times, seen, settings)
    print(f"Result page: {chosen.page.resolve()}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
