"""Plays the agreed test of "No sound" and writes one result page.

    python tools/no_sound_trial.py

Real songs go through the real sound input, analyzer and effects, on a made-up clock and without a sound card or lamps:
nothing is heard and nothing is lit. The music stops for 5 minutes, then returns, in four ways:

    paused   the music is paused on the computer: Windows then sends nothing at all
    aux      the aux cable is pulled out: a click, a mains hum 25 dB under the music, a click when it is back
    usb      the USB input is pulled out: nothing arrives, and the input is only open again RECONNECT_S after its return
    spotify  the music is paused on the Spotify road, where the speakers play 5 s behind

Times are counted from the moment the room hears the music stop, or start again.
"""
import argparse
import base64
import html
import io
import json
import os
import platform
import sys
import time
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

SR, CHUNK, FPS = 44100, 1024, 30
BEFORE_S, AFTER_S = 40.0, 25.0
RECONNECT_S = 1.5               # a try every second, and half a second to open
CALM_LIMIT_S, BACK_LIMIT_S = 3.0, 5.0
BEAT_LIMIT_S = 1.0              # a beat already on its way may still be played
SONGS = ("08", "14", "18")
CASES = {"paused": "Music paused on the computer", "aux": "Aux cable pulled out, with a hum",
         "usb": "USB input pulled out", "spotify": "Music paused, Spotify road (5 s behind)"}


def hum(n, music):
    """Mains hum as an open cable gives it, 25 dB under the music."""
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * 50 * k * t + k) / k for k in range(1, 12)) + 0.02 * np.random.default_rng(3).standard_normal(n)
    x *= np.sqrt(np.mean(music ** 2)) * 10 ** (-25 / 20) / np.sqrt(np.mean(x ** 2))
    x[:200] = x[-200:] = 0.8
    return x


def play(job):
    case, song, silence_s = job
    import core.AppConfigStore as store
    from connectors.Local_Microphone import Local_Microphone
    from core.Mode_master import Mode_master
    from music.api import Listener
    from research.scoreboard.live_beat import AUDIO, _file, _load
    from tools.listener_config import build_listener_infos

    delay = 5.0 if case == "spotify" else 0.0
    mono = _load(AUDIO / _file(song))[20 * SR:]
    stop, back = BEFORE_S, BEFORE_S + silence_s
    n = int((back + AFTER_S) * SR)
    sound = np.zeros(n)
    a, b = int(stop * SR), int(back * SR)
    sound[:a], sound[b:] = mono[:a], mono[a:a + n - b]
    if case == "aux":
        sound[a:b] = hum(b - a, mono[:a])
    gone = {"paused": (stop, back), "usb": (stop, back + RECONNECT_S)}.get(case, (n, n))

    clock = types.SimpleNamespace(t=1000.0)
    info = types.SimpleNamespace(currentTime=0.0, inputBufferAdcTime=0.0)
    infos = build_listener_infos()
    infos.update(fakeDelay=delay, hardware_profile="full", HARDWARE_MODE="simulation")
    frames, cover, beats = [], [], []
    np.random.seed(1)
    with patch("time.time", lambda: clock.t), patch("time.monotonic", lambda: clock.t), \
            patch.object(store.AppConfigStore, "persist_app_config_debounced", lambda *_: None):
        listener = Listener(infos)
        sound_in = Local_Microphone(listener, infos)
        strips = [_Strip(785), _Strip(519)]
        show = Mode_master(listener, infos, *strips)
        listener.is_externally_clocked = True
        t0, sent = clock.t, 0
        out = np.zeros((CHUNK, 2))
        for j in range(1, int(n / SR * 60)):
            now = j / 60.0
            while (sent + CHUNK) / SR <= now:
                at, sent = sent, sent + CHUNK
                if gone[0] <= sent / SR < gone[1]:
                    continue
                clock.t = t0 + sent / SR
                block = sound[at:sent].reshape(-1, 1)
                sound_in.audio_callback(*((block, out) if delay else (block,)), CHUNK, info, None)
            clock.t = t0 + now
            sound_in.step_analyzer()
            if j % (60 // FPS) == 0:
                _finish(show.update())
                if listener.is_beat:
                    beats.append(now)
                cover.append(show.calm.cover)
                frames.append(np.concatenate([s.lit[::8] for s in strips]).astype(np.uint8))
    cover, beats, when = np.array(cover), np.array(beats), (np.arange(len(cover)) + 1) / FPS
    stop, back = stop + delay, back + delay
    quiet = (when > stop) & (when < back)
    after = when >= back
    in_silence = beats[(beats > stop) & (beats < back)]
    return {
        "case": case, "song": _file(song).rsplit(".", 1)[0],
        "false_calm": bool(cover[when < stop].any()),
        "calm_s": _first(when[quiet], cover[quiet] >= 1.0, stop),
        "stays_calm": bool((cover[quiet & (when > stop + CALM_LIMIT_S)] >= 1.0).all()),
        "last_beat_s": float(in_silence[-1] - stop) if len(in_silence) else 0.0,
        "back_s": _first(when[after], cover[after] <= 0.0, back),
        "stays_back": bool((cover[when > back + BACK_LIMIT_S] <= 0.0).all()),
        "beat_s": float(beats[beats >= back][0] - back) if (beats >= back).any() else None,
        "brightest_calm": int(max(f.max() for f, q in zip(frames, quiet & (cover >= 1.0)) if q)),
        "film": _film(frames, when, stop, back) if song == SONGS[0] else None,
    }


class _Strip:
    """Keeps the picture that was shown."""

    def __init__(self, n):
        self.now, self.lit = np.zeros((n, 3), dtype=np.int32), np.zeros((n, 3), dtype=np.int32)

    def __len__(self):
        return len(self.now)

    def __setitem__(self, where, value):
        self.now[where] = value

    def __getitem__(self, where):
        return self.now[where]

    def show(self):
        self.lit[:] = self.now


def _finish(coroutine):
    try:
        while True:
            coroutine.send(None)
    except StopIteration:
        pass


def _first(when, true, since):
    return float(when[np.argmax(true)] - since) if true.any() else None


def _film(frames, when, stop, back):
    """The lamps (top to bottom) over time, 5 s before and 10 s after the stop, then the same around the return."""
    from PIL import Image
    parts = [np.array(frames)[(when > t - 5) & (when <= t + 10)] for t in (stop, back)]
    gap = np.full((6, parts[0].shape[1], 3), 255, dtype=np.uint8)
    picture = Image.fromarray(np.concatenate([parts[0], gap, parts[1]]).transpose(1, 0, 2))
    data = io.BytesIO()
    picture.save(data, "PNG")
    return base64.b64encode(data.getvalue()).decode()


def checks(rows):
    """(name, passed, measured, limit) for the page."""
    def worst(key):
        values = [r[key] for r in rows]
        return None if None in values else max(values)

    def seconds(v):
        return "never" if v is None else f"{v:.1f} s"

    calm, beat, back = worst("calm_s"), worst("last_beat_s"), worst("back_s")
    return [
        ("The calm look is there", calm is not None and calm <= CALM_LIMIT_S and all(r["stays_calm"] for r in rows),
         f"after {seconds(calm)} at worst, and it stays", f"{CALM_LIMIT_S:.0f} s"),
        ("No beat during the silence", beat <= BEAT_LIMIT_S, f"last one {seconds(beat)} after the stop at worst",
         f"none after {BEAT_LIMIT_S:.0f} s"),
        ("The show is back", back is not None and back <= BACK_LIMIT_S and all(r["stays_back"] for r in rows),
         f"after {seconds(back)} at worst", f"{BACK_LIMIT_S:.0f} s"),
        ("The calm look never comes during the music", not any(r["false_calm"] for r in rows), "never" if not any(
            r["false_calm"] for r in rows) else "it came", "never"),
    ]


def write_page(path, rows, silence_s):
    def cell(v, unit=" s"):
        return "never" if v is None else f"{v:.1f}{unit}"

    lines = "".join(f"<tr><td class={'ok' if ok else 'bad'}>{'green' if ok else 'red'}</td><td>{html.escape(name)}</td>"
                    f"<td>{html.escape(got)}</td><td>{html.escape(limit)}</td></tr>" for name, ok, got, limit in checks(rows))
    detail = "".join(f"<tr><td>{html.escape(CASES[r['case']])}</td><td>{html.escape(r['song'])}</td><td>{cell(r['calm_s'])}</td>"
                     f"<td>{cell(r['last_beat_s'])}</td><td>{cell(r['back_s'])}</td><td>{cell(r['beat_s'])}</td></tr>" for r in rows)
    films = "".join(f"<h2>{html.escape(CASES[r['case']])}</h2><img alt='The lamps over time' "
                    f"src='data:image/png;base64,{r['film']}'><p class=scale><span>5 s before the stop, to 10 s after</span>"
                    f"<span>5 s before the return, to 10 s after</span></p>" for r in rows if r["film"])
    path.write_text(f"""<!DOCTYPE html><html lang=en><meta charset=utf-8><title>No sound: result</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#222;background:#fff}}
table{{border-collapse:collapse;width:100%;margin:1rem 0}}td,th{{text-align:left;padding:.4rem .6rem;border-bottom:1px solid #ddd}}
.ok{{color:#0a7a2f;font-weight:600}}.bad{{color:#c0182b;font-weight:600}}img{{width:100%;height:200px;image-rendering:pixelated}}
.scale{{display:flex;justify-content:space-between;margin:0;color:#666;font-size:14px}}</style>
<h1>No sound: result</h1><p>{len(rows)} runs, silence of {silence_s / 60:.0f} minutes each, on {platform.system()}. Recorded songs on a
made-up clock: no real cable was pulled and no lamp was lit.</p>
<table><tr><th></th><th>Test</th><th>Measured</th><th>Limit</th></tr>{lines}</table>
<table><tr><th>What stops the sound</th><th>Song</th><th>Calm after</th><th>Last beat</th><th>Show back after</th><th>First beat after</th></tr>
{detail}</table>{films}
<p>In the pictures time runs from left to right, and each line is a lamp (one in eight).</p></html>""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--page", type=Path, default=Path("no_sound_result.html"))
    parser.add_argument("--silence", type=float, default=300.0, help="seconds")
    parser.add_argument("--songs", type=int, default=len(SONGS))
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    began = time.time()
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(play, [(c, s, args.silence) for c in CASES for s in SONGS[:args.songs]]))
    write_page(args.page, rows, args.silence)
    for r in rows:
        print(json.dumps({k: round(v, 2) if isinstance(v, float) else v for k, v in r.items() if k != "film"}, ensure_ascii=False))
    for name, ok, got, limit in checks(rows):
        print("green" if ok else "RED  ", name, "|", got, "| limit", limit)
    print(f"{time.time() - began:.0f} s, page: {args.page}")
    sys.exit(0 if all(c[1] for c in checks(rows)) else 1)


if __name__ == "__main__":
    main()
