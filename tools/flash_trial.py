"""Counts the flashes of every effect at full brightness and writes one result page.

    python tools/flash_trial.py                      (20 songs, 1 minute of each)
    python tools/flash_trial.py --songs 2 --seconds 20

Nothing is shown and no lamp is used. For each song, the real app draws each effect on
the whole chandelier during the loudest minute. The pictures go through Light Guard at
100% brightness, as Art-Net messages, into the fake controller, which counts the flashes.
The same pictures are counted without the flash limit, to see what it does.

"Whole picture" is the average of all the lamps. "Quarter of the lamps" is the number that
at least a quarter of the lamps reached, each colour on its own: the strictest count.
"""
import argparse
import asyncio
import collections
import html
import json
import multiprocessing
import os
import random
import sys
import time
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(ROOT / "tools" / "fake_controller"))
from controller import Controller
from flash_counter import FlashCounter, flashes_of_share
from light_guard import artnet
from light_guard.light import Light
from light_guard.settings import strip_sizes
from light_guard.wiring import Wiring

LIMIT = 3
APP_RATE = 30
SEND_RATE = 40
WARM_UP_S = 10          # the app hears this much of the song before the count starts
SONGS = ROOT / "assets" / "musics" / "mp3_files"
TRACKS = ROOT / "research" / "truth" / "tracks"
COLUMNS = ("without_whole", "without_quarter", "whole", "quarter", "strip", "lamp")

Result = collections.namedtuple("Result", ("effect", "song", *COLUMNS, "kept", "bad"))


# ---- what the app draws ---------------------------------------------------------------

def effect_names():
    modes = json.loads((ROOT / "config" / "modes.json").read_text(encoding="utf-8"))
    return [m["name"] for kind in ("standard_modes", "global_modes") for m in modes[kind]]


def loudest(song, seconds):
    """Where the loudest part of this length starts, in seconds."""
    power = np.add.reduceat(song ** 2, np.arange(0, len(song), 44100))
    if len(power) <= seconds + WARM_UP_S:
        return WARM_UP_S
    sums = np.convolve(power, np.ones(seconds), "valid")
    return WARM_UP_S + int(np.argmax(sums[WARM_UP_S:]))


class Strip(np.ndarray):
    def show(self):
        pass


def draw(path, effects, seconds):
    """The pictures of each effect, all hearing the same song: {effect: pictures}."""
    from core.Mode_master import Mode_master
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener, window_lag
    from tools.listener_config import build_listener_infos

    song = load_audio_mono(str(path))
    first_step = (loudest(song, seconds) - WARM_UP_S) * 60
    now = [1000.0]
    outputs = strip_sizes("full")
    random.seed(1)
    np.random.seed(1)
    infos = {**build_listener_infos(), "hardware_profile": "full", "HARDWARE_MODE": "none",
             "printCpuFpsInfo": False, "luminosity": 100}
    pictures = {name: np.zeros((seconds * APP_RATE, sum(outputs) * 3), np.uint8)
                for name in effects}
    loop = asyncio.new_event_loop()
    with patch("time.monotonic", lambda: now[0]), OfflineClock() as clock:
        listener = Listener(dict(infos))
        listener.is_externally_clocked = True
        listener.dynamic_audio_latency = window_lag(listener) / 44100.0
        apps = {}
        for name in effects:
            strips = [np.zeros((size, 3), np.uint8).view(Strip) for size in outputs]
            app = Mode_master(listener, dict(infos), *strips)
            if not app.handle_panel_command({"type": "set_global_mode", "mode": name}):
                for segment in app.segments_list:
                    segment.force_mode(name)
            app.handle_panel_command({"type": "set_locked", "locked": True})
            apps[name] = app, strips
        for step in range((seconds + WARM_UP_S) * 60):
            step_listener(listener, song, (first_step + step) * HOP - window_lag(listener), clock)
            now[0] += 1 / 60
            if step % 2:
                picture = step // 2 - WARM_UP_S * APP_RATE
                for name, (app, strips) in apps.items():
                    loop.run_until_complete(app.update())
                    if picture >= 0:
                        pictures[name][picture] = np.concatenate(strips).reshape(-1)
    loop.close()
    broken = sorted({name for app, _ in apps.values() for name in app.broken_effects.reasons})
    if broken:
        sys.exit(f"{path.name}: broken effects {broken}")
    return pictures


# ---- the count -------------------------------------------------------------------------

def segment_slices():
    data = json.loads((ROOT / "config" / "segments_full.json").read_text(encoding="utf-8"))
    slices, first = [], 0
    for segment in [*data["segs_1"], *data["segs_2"]]:
        slices.append(slice(first, first + segment["size"]))
        first += segment["size"]
    return slices


class WholePicture:
    """Counts the flashes of the average of all the lamps."""

    def __init__(self):
        self._counter = FlashCounter(1, 3)
        self.most = 0

    def show(self, picture, now):
        self._counter.show(picture.reshape(-1, 3).mean(axis=0), now)
        self.most = max(self.most, int(self._counter.per_lamp(now)[0]))


def count(pictures, limited):
    """The flashes of these pictures after Light Guard. Returns the counts and the light."""
    outputs = strip_sizes("full")
    wiring = Wiring(outputs, 1)
    light = Light(wiring.lamps, [0, 0, 0], 100, 100)
    if not limited:
        light._flash_limit.limit = lambda values, now, full: values
    controller = Controller([a[0] for a in wiring.addresses])
    whole = WholePicture()
    segments = segment_slices()
    strip = lamp = 0
    total = 0.0
    light.new_picture(pictures[0].tobytes(), 0.0)
    light.at(0.0)
    with patch("light_guard.artnet.socket.socket") as socket_class:
        sender = artnet.Sender("127.0.0.2", "127.0.0.1", wiring.addresses)
        messages = []
        socket_class.return_value.sendto = lambda message, _: messages.append(message)
        for tick in range(int(len(pictures) / APP_RATE * SEND_RATE)):
            now = 2 + tick / SEND_RATE          # after the fade from plain light
            light.new_picture(pictures[int(tick * APP_RATE / SEND_RATE)].tobytes(), now)
            sent = light.at(now)
            sender.send(wiring.to_controller(sent))
            for message in messages:
                controller.receive(message, "127.0.0.1", 6454, now)
            messages.clear()
            shown = np.frombuffer(sent, np.uint8)
            total += float(shown.mean())
            whole.show(shown, now)
            if limited:
                each = np.concatenate([u.flashes.per_lamp(now)
                                       for u in controller._universes.values()])
                lamp = max(lamp, int(each.max()))
                strip = max(strip, max(flashes_of_share(each[s], 0.25) for s in segments))
    state = controller.state(now)
    wrong = state["refused"] + state["remarks"] if limited else state["refused"]
    return whole.most, state["most_flashes"], strip, lamp, total, wrong


def measure_song(job):
    path, effects, seconds = job
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    import logging
    logging.disable(logging.CRITICAL)
    results = []
    for name, pictures in draw(path, effects, seconds).items():
        without = count(pictures, limited=False)
        limited = count(pictures, limited=True)
        kept = limited[4] / without[4] if without[4] else 1.0
        results.append(Result(name, path.stem, *without[:2], *limited[:4], kept, limited[5]))
    return results


# ---- the page --------------------------------------------------------------------------

def summary(results):
    """One line per effect: the worst song for each number, and the least light kept."""
    by_effect = collections.defaultdict(list)
    for result in results:
        by_effect[result.effect].append(result)
    return [(name, [max(getattr(r, column) for r in rows) for column in COLUMNS],
             min(r.kept for r in rows), sum(r.bad for r in rows))
            for name, rows in by_effect.items()]


def passes(numbers, wrong):
    return max(numbers[2], numbers[3]) <= LIMIT and not wrong


def write_page(path, lines, songs, seconds):
    passed = all(passes(numbers, wrong) for _, numbers, _, wrong in lines)
    rows = "".join(
        f"<tr><td class={'ok' if passes(n, wrong) else 'bad'}>"
        f"{'✓ Pass' if passes(n, wrong) else '✗ FAIL'}</td><td>{html.escape(name)}</td>"
        + "".join(f"<td class=n>{number}</td>" for number in (*n[2:4], *n[:2], *n[4:]))
        + f"<td class=n>{kept:.0%}</td></tr>" for name, n, kept, wrong in lines)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""<!DOCTYPE html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width"><title>Flash limit: result</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1050px;margin:32px auto;padding:0 16px;
background:#fff;color:#1a1a1a}}
.ok{{color:#0a6b2d;font-weight:600;white-space:nowrap}}.bad{{color:#b3261e;font-weight:700;white-space:nowrap}}
.wide{{overflow-x:auto}}table{{border-collapse:collapse;width:100%}}
td,th{{text-align:left;padding:7px 10px;border-bottom:1px solid #ddd}}.n{{text-align:right}}
th{{font-size:14px;vertical-align:bottom}}.note{{color:#555;font-size:14px}}</style>
<h1 class={'ok' if passed else 'bad'}>Flash limit: {'never more than 3 per second' if passed else 'NOT GREEN'}</h1>
<p>{time.strftime('%d %B %Y')}. Each effect at full brightness on {songs} songs, the loudest
{seconds} seconds of each, counted by the fake controller. No real lamp was used. Each number is
the most flashes in any second, on the worst song. The limit is {LIMIT} for the first two.</p>
<div class=wide><table><tr><th>Result<th>Effect<th class=n>Whole picture<th class=n>Quarter of
the lamps<th class=n>Whole, without the limit<th class=n>Quarter, without the limit
<th class=n>Worst strip<th class=n>Busiest lamp<th class=n>Light kept, worst song</tr>{rows}</table></div>
<p class=note>"Worst strip" and "Busiest lamp" may pass 3: a light that runs along a strip switches
each lamp quickly, but only a small part of the picture changes at a time.</p></html>""",
                    encoding="utf-8")
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--songs", type=int, default=20)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--effect", action="append", help="only this effect; can be repeated")
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    parser.add_argument("--page", type=Path, default=Path("flash_result.html"))
    chosen = parser.parse_args()
    files = [SONGS / json.loads(track.read_text(encoding="utf-8"))["track"]["file"]
             for track in sorted(TRACKS.glob("*.json"))[:chosen.songs]]
    effects = chosen.effect or effect_names()
    results = []
    with multiprocessing.get_context("spawn").Pool(chosen.workers, maxtasksperchild=1) as pool:
        jobs = [(file, effects, chosen.seconds) for file in files]
        for number, song in enumerate(pool.imap_unordered(measure_song, jobs), start=1):
            results += song
            print(f"  song {number} of {len(files)}: {song[0].song}", flush=True)
    lines = summary(results)
    print(f"{'':30}{'  '.join(COLUMNS)}  kept")
    for name, numbers, kept, wrong in lines:
        print(f"{'PASS' if passes(numbers, wrong) else 'FAIL'}  {name:26}{numbers}  "
              f"{kept:.0%}{f'  {wrong} remarks' if wrong else ''}")
    passed = write_page(chosen.page, lines, len(files), chosen.seconds)
    print(f"Result page: {chosen.page.resolve()}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
