"""Plays the agreed test of MIDI and writes one result page.

    python tools/midi_trial.py                      notes and clock received by another program on this computer
    python tools/midi_trial.py --port "USB MIDI"    the same through a real MIDI port, notes not received back

Three songs and one hard cut between two songs go through the real sound input and analyzer, in real time and without a
sound card: nothing is heard. The app tells the beat to midi_out, and a third program writes down what arrives and when.
Then the app is killed 5 times in the middle of a note.
"""
import argparse
import base64
import html
import io
import json
import platform
import socket
import struct
import subprocess
import sys
import tempfile
import time
import types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SR, CHUNK, NOTE = 44100, 1024, 60
SONGS = {"Pumped Up Kicks": [("08", 40.0)], "Nightcall": [("14", 60.0)], "Palladium": [("18", 60.0)],
         "Hard cut": [("08", 40.0), ("18", 60.0)]}
WORSE_LIMIT, JITTER_LIMIT_MS, FOUND_LIMIT_S, CRASHES, OFF_LIMIT_S = 2.0, 2.0, 8.0, 5, 0.5


# ---- the program that receives ------------------------------------------------

def left_at(data):
    """When a message left midi_out (midi_out/port.py): what a cable would carry."""
    return struct.unpack("<d", data[-8:])[0]


def receive(port, path):
    """Writes down each message with the instant it left, until it hears nothing for 8 s."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", port))
    s.settimeout(60.0)
    got = []
    try:
        while True:
            data = s.recv(16)
            got.append((left_at(data), list(data[:-8])))
            s.settimeout(8.0)
    except TimeoutError:
        Path(path).write_text(json.dumps(got))


# ---- the app ------------------------------------------------------------------

def song(name, seconds):
    """The sound of a part, its beats, and what may be graded."""
    from research.scoreboard.live_beat import AUDIO, _file, _load, known_beats
    parts = SONGS[name]
    each, sound, beats, ok, no_beat = seconds / len(parts), [], [], [], []
    for i, (track, a) in enumerate(parts):
        sound.append(_load(AUDIO / _file(track))[int(a * SR):int((a + each) * SR)])
        t, may, none = known_beats(track)
        k = (t >= a) & (t < a + each)
        beats.append(t[k] - a + i * each)
        ok.append(may[k])
        no_beat += [(max(p, a) - a + i * each, min(q, a + each) - a + i * each) for p, q in none if q > a and p < a + each]
    return np.concatenate(sound), np.concatenate(beats), np.concatenate(ok), no_beat


def run_app(name, seconds, port, path):
    from connectors.Local_Microphone import Local_Microphone
    from connectors.Midi_beat import MidiBeat
    from music.api import Listener
    from research.scoreboard.live_beat import LED_LATENCY
    from tools.listener_config import build_listener_infos

    sound = song(name, seconds)[0]
    infos = build_listener_infos()
    infos.update(fakeDelay=0.0, led_latency=LED_LATENCY)
    info = types.SimpleNamespace(currentTime=0.0, inputBufferAdcTime=0.0)
    listener = Listener(infos)
    sound_in = Local_Microphone(listener, infos)
    midi = MidiBeat({"port": port, "note": NOTE, "clock": True}, LED_LATENCY)
    midi.start()
    beats = []

    def tick(is_beat, next_in, heard):
        midi.tick(is_beat, next_in, heard)
        if is_beat:
            beats.append(time.perf_counter() + LED_LATENCY)

    listener.on_tick = tick
    time.sleep(1.5)
    began, sent = time.perf_counter(), 0
    while sent + CHUNK <= len(sound):
        while (sent + CHUNK) / SR <= time.perf_counter() - began and sent + CHUNK <= len(sound):
            sound_in.audio_callback(sound[sent:sent + CHUNK].reshape(-1, 1), CHUNK, info, None)
            sent += CHUNK
        sound_in.step_analyzer()
        time.sleep(1 / 120)
    midi.close()
    Path(path).write_text(json.dumps({"began": began, "beats": beats}))


def run_short(port):
    """120 beats a minute, exactly, until killed."""
    from connectors.Midi_beat import MidiBeat
    midi = MidiBeat({"port": port, "note": NOTE, "clock": True}, 0.0)
    midi.start()
    began, last = time.perf_counter(), 0
    while True:
        beat = (time.perf_counter() - began) * 2
        midi.tick(int(beat) > last, (1 - beat % 1) / 2, True)
        last = int(beat)
        time.sleep(1 / 60)


# ---- measures -----------------------------------------------------------------

def me(*words):
    return subprocess.Popen([sys.executable, str(Path(__file__).resolve()), *map(str, words)], cwd=ROOT)


def crash(ticks_first=0):
    """Kills the app while a note is on, after `ticks_first` clock ticks. Returns how long the note stayed on (None when
    it never ended) and, for each tick, when it left and when it arrived here."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    s.settimeout(20.0)
    app, on, ticks = me("--part", "short", "--port", f"udp:{s.getsockname()[1]}"), 0, []
    status = 0
    while on < 2 or len(ticks) < ticks_first or status != 0x90:
        data = s.recv(16)
        status = data[0]
        on += status == 0x90
        if status == 0xF8:
            ticks.append((left_at(data), time.perf_counter()))
    began, ended, left_on = time.perf_counter(), None, True
    app.kill()
    app.wait()
    s.settimeout(3.0)
    try:
        while True:
            data = s.recv(16)
            left_on = left_on if data[0] not in (0x80, 0x90) else data[0] == 0x90
            ended = ended if left_on or ended is not None else left_at(data) - began
    except TimeoutError:
        s.close()
    return (None if left_on else ended), ticks


def measure(name, seconds, got, app):
    from research.scoreboard.live_beat import score
    _, beats, ok, no_beat = song(name, seconds)
    t = np.array([a for a, _ in got]) - app["began"]
    kind = np.array([m[0] for _, m in got])
    notes, ticks = t[kind == 0x90], t[kind == 0xF8]
    graded = [score(x[x >= 0], beats, ok, no_beat, seconds) for x in (notes, np.array(app["beats"]) - app["began"])]
    fits = np.lib.stride_tricks.sliding_window_view(ticks, 25)
    x = np.arange(25) - 12.0
    slope = (fits - fits.mean(1, keepdims=True)) @ x / (x @ x)
    tempo, at = 60.0 / (24 * slope), fits[:, 12]
    true_at, true = beats[1:], 60.0 / np.diff(beats)
    wanted = np.interp(at, true_at, np.convolve(np.pad(true, 2, "edge"), np.ones(5) / 5, "valid"))
    near = np.min([np.abs(tempo / (wanted * f) - 1) for f in (0.5, 1, 2)], axis=0) < 0.03     # half or double also follows
    found = None
    if len(SONGS[name]) > 1:
        after = np.flatnonzero(at > seconds / 2)
        steady = [i for i in after if near[(at >= at[i]) & (at < at[i] + 4)].all()]
        found = float(at[steady[0]] - seconds / 2) if steady else None
    on = np.cumsum(np.isin(kind, (0x90, 0x80)) * np.where(kind == 0x90, 1, 0))
    return {"part": name, "notes": graded[0]["score"], "app": graded[1]["score"], "offset_ms": graded[0]["offset_ms"],
            "sent": int(on[-1]), "ended": bool(kind[np.isin(kind, (0x80, 0x90))][-1] == 0x80),
            "tempo_right": round(100 * float(near.mean())),
            "found_s": found, "chart": chart(at, tempo, true_at, true, seconds)}


def chart(at, tempo, true_at, true, seconds):
    from PIL import Image, ImageDraw
    w, h, low, high = 1000, 180, 50, 200
    picture = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(picture)

    def spot(t, v):
        return t / seconds * w, h - (min(high, max(low, v)) - low) / (high - low) * h

    for v in (60, 90, 120, 150, 180):
        draw.line([(0, spot(0, v)[1]), (w, spot(0, v)[1])], fill="#e4e4e4")
        draw.text((2, spot(0, v)[1] - 12), str(v), fill="#888888")
    for t, v in zip(true_at, true):
        x, y = spot(t, v)
        draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill="#e08a00")
    draw.line([spot(t, v) for t, v in zip(at[::6], tempo[::6])], fill="#1558b0", width=2)
    data = io.BytesIO()
    picture.save(data, "PNG")
    return base64.b64encode(data.getvalue()).decode()


def irregular(ticks):
    """How far 99 ticks in 100 stay from a perfectly regular clock, in ms."""
    place = np.arange(len(ticks))
    return 1000 * float(np.percentile(np.abs(ticks - np.polyval(np.polyfit(place, ticks, 1), place)), 99))


def checks(rows, crashes, jitter):
    worst = max(r["app"] - r["notes"] for r in rows)
    found = [r["found_s"] for r in rows if r["part"] == "Hard cut"][0]
    stuck = [c for c in crashes if c is None]
    return [
        ("The notes are as good as the beat", worst <= WORSE_LIMIT, ", ".join(f"{r['notes']:.0f} for {r['app']:.0f}" for r in rows),
         f"{WORSE_LIMIT:.0f} points less"),
        ("No note stays on", not stuck and max(crashes) <= OFF_LIMIT_S and all(r["ended"] for r in rows),
         f"{len(crashes) - len(stuck)} of {len(crashes)} crashes" + ("" if stuck else f", off {1000 * max(crashes):.0f} ms after at worst"),
         f"all, {OFF_LIMIT_S} s"),
        ("The clock is regular", jitter[0] <= JITTER_LIMIT_MS, f"on a steady beat, 99 ticks in 100 leave within {jitter[0]:.2f} ms "
         f"(arrive within {jitter[1]:.2f} ms in the test's own receiver)", f"{JITTER_LIMIT_MS:.0f} ms"),
        ("The clock finds the new song", found is not None and found <= FOUND_LIMIT_S,
         "never" if found is None else f"{found:.1f} s after the cut", f"{FOUND_LIMIT_S:.0f} s"),
    ]


def write_page(path, rows, crashes, jitter):
    lines = "".join(f"<tr><td class={'ok' if ok else 'bad'}>{'green' if ok else 'red'}</td><td>{name}</td><td>{html.escape(got)}</td>"
                    f"<td>{limit}</td></tr>" for name, ok, got, limit in checks(rows, crashes, jitter))
    charts = "".join(f"<h2>{r['part']}</h2><p>Notes {r['notes']} out of 100, the app's own beat {r['app']}. {r['sent']} notes.</p>"
                     f"<img alt='Tempo over time' src='data:image/png;base64,{r['chart']}'>" for r in rows)
    path.write_text(f"""<!DOCTYPE html><html lang=en><meta charset=utf-8><title>MIDI: result</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#222;background:#fff}}
table{{border-collapse:collapse;width:100%;margin:1rem 0}}td,th{{text-align:left;padding:.4rem .6rem;border-bottom:1px solid #ddd}}
.ok{{color:#0a7a2f;font-weight:600}}.bad{{color:#c0182b;font-weight:600}}img{{width:100%}}</style><h1>MIDI: result</h1>
<p>On {platform.system()}, received by another program on the same computer. No MIDI cable and no console.</p>
<table><tr><th></th><th>Test</th><th>Measured</th><th>Limit</th></tr>{lines}</table>{charts}
<p>Blue: the tempo another screen reads from the MIDI clock. Orange: the tempo between two real beats of the song. Half or
double the real tempo also follows the music.</p></html>""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--page", type=Path, default=Path("midi_result.html"))
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--port", default=None)
    parser.add_argument("--part", help=argparse.SUPPRESS)
    parser.add_argument("--file", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.part == "receive":
        return receive(int(args.port), args.file)
    if args.part == "short":
        return run_short(args.port)
    if args.part:
        return run_app(args.part, args.seconds, args.port, args.file)
    if args.port:
        return run_app("Palladium", args.seconds, args.port, Path(tempfile.gettempdir()) / "midi_trial.json")

    with tempfile.TemporaryDirectory() as folder:
        folder, running = Path(folder), []
        for i, name in enumerate(SONGS):
            port = 9870 + i
            running.append(me("--part", "receive", "--port", port, "--file", folder / f"{i}.got"))
            running.append(me("--part", name, "--seconds", args.seconds, "--port", f"udp:{port}", "--file", folder / f"{i}.app"))
        for program in running:
            program.wait()
        rows = [measure(name, args.seconds, json.loads((folder / f"{i}.got").read_text()), json.loads((folder / f"{i}.app").read_text()))
                for i, name in enumerate(SONGS)]
    ended, ticks = crash(ticks_first=400)           # alone on the computer, as in a bar
    ticks = np.array(ticks[24:])
    jitter = irregular(ticks[:, 0]), irregular(ticks[:, 1])
    with ThreadPoolExecutor(CRASHES) as pool:
        crashes = [ended] + [c for c, _ in pool.map(crash, [0] * (CRASHES - 1))]
    write_page(args.page, rows, crashes, jitter)
    for r in rows:
        print({k: v for k, v in r.items() if k != "chart"})
    results = checks(rows, crashes, jitter)
    for name, ok, got, limit in results:
        print("green" if ok else "RED  ", name, "|", got, "| limit", limit)
    sys.exit(0 if all(r[1] for r in results) else 1)


if __name__ == "__main__":
    main()
