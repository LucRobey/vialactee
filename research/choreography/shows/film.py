"""Films the programme: one H.264 clip with its music per item, and `clips.json` with what each clip shows.

    python -m research.choreography.shows.film [--out folder] [--only The_band_mode ...] [--song 19]

One pass of each song draws all the clips of that song (about 10 s of computing a minute of song). The clips hold
music, so they are never committed.
"""
from __future__ import annotations

import argparse
import importlib
import json
import subprocess
from pathlib import Path
from typing import Any, List, Sequence, Tuple

import numpy as np
from scipy.ndimage import gaussian_filter

from research.choreography.layout import REPO, Layout, load_layout
from research.choreography.profile import flashes_per_second, light
from research.choreography.render import FPS, screen_values
from research.choreography.shows.programme import PROGRAMME, Item
from research.choreography.shows.stage import SR, load_song, perform, solo

VIDEO_FPS = 30
SCALE = 2.0


def find(code: str) -> Any:
    """What builds the show: a lab mode, a mode of the installation, or a show."""
    for module in (f"research.choreography.candidates.{code}", f"modes.{code}"):
        try:
            return solo(getattr(importlib.import_module(module), code))
        except ModuleNotFoundError as error:
            if error.name != module:
                raise
    for module in ("transitions", "ideas"):
        found = getattr(importlib.import_module(f"research.choreography.shows.{module}"), code, None)
        if found is not None:
            return found
    raise KeyError(code)


def tracks() -> dict:
    listed = json.loads((REPO / "research/analyzer_trials/tracks.json").read_text(encoding="utf-8"))
    return {t["id"]: REPO / listed["audio_dir"] / t["file"] for t in listed["tracks"]}


def sound_of(song: str) -> np.ndarray:
    """A song of the list, or one of the two made-up sequences."""
    files = tracks()
    if song in files:
        return load_song(str(files[song]))
    parts, silence = {
        "ending": (((("01"), -60.0, None, 0.3), ("08", 2.0, 32.0, 1.0)), 4.5),
        "evening": ((("02", 60.0, 85.0, 2.0), ("10", 20.0, 45.0, 2.0), ("17", 60.0, 85.0, 2.0), ("09", 40.0, 65.0, 2.0), ("16", 60.0, 80.0, 2.0)), 5.0),
    }[song]
    out: List[np.ndarray] = []
    for track, start, end, fade_s in parts:
        whole = load_song(str(files[track]))
        cut = whole[int(start * SR) : None if end is None else int(end * SR)].copy()
        n = int(fade_s * SR)
        cut[-n:] *= np.linspace(1.0, 0.0, n) ** 2
        out += [cut, np.zeros(int(silence * SR), dtype=np.float32)]
    return np.concatenate(out)


def paint(frame: np.ndarray, layout: Layout, size: Tuple[int, int]) -> np.ndarray:
    """One picture of the room, with a soft glow around the lamps."""
    h, w = size
    image = np.zeros((h, w, 3), dtype=np.float32)
    x = (layout.xy[:, 0] * SCALE + 22).astype(int)
    y = (layout.xy[:, 1] * SCALE + 22).astype(int)
    for dy in range(3):
        for dx in range(3):
            np.maximum.at(image, (y + dy, x + dx), frame)
    small = image[::2, ::2]
    glow = gaussian_filter(small, (5, 5, 0), truncate=2.5) * 2.4
    return np.clip(image + np.repeat(np.repeat(glow, 2, axis=0), 2, axis=1), 0, 255).astype(np.uint8)


def write_clip(path: Path, rooms: Sequence[np.ndarray], layout: Layout, sound: np.ndarray) -> None:
    h, w = int(245 * SCALE) + 46, int(431 * SCALE) + 50
    h, w = h + h % 2, w + w % 2
    raw = path.with_suffix(".f32")
    n = int(0.04 * SR)
    sound = sound.copy()
    sound[:n] *= np.linspace(0, 1, n)
    sound[-8 * n :] *= np.linspace(1, 0, 8 * n)
    raw.write_bytes(sound.astype(np.float32).tobytes())
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w * len(rooms)}x{h}", "-r", str(VIDEO_FPS), "-i", "-",
               "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", str(raw), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
               "-threads", "1", "-c:a", "aac", "-b:a", "112k", "-shortest", "-movflags", "+faststart", str(path)]
    pipe = subprocess.Popen(command, stdin=subprocess.PIPE)
    assert pipe.stdin is not None
    step = int(FPS // VIDEO_FPS)
    count = min(len(r) for r in rooms)
    for k in range(0, count, step):
        # two ticks per picture: keep the brighter one, so that a one-tick flash is not lost
        picture = np.concatenate([paint(screen_values(r[k : k + step].max(axis=0)), layout, (h, w)) for r in rooms], axis=1)
        pipe.stdin.write(picture.tobytes())
    pipe.stdin.close()
    if pipe.wait():
        raise RuntimeError(f"ffmpeg failed on {path.name}")
    raw.unlink()
    lit = rooms[-1][: count - int(FPS)].mean(axis=(1, 2))
    still = float(np.flatnonzero(lit >= np.quantile(lit, 0.9))[0]) / FPS        # a picture with plenty of light
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(still), "-i", str(path), "-frames:v", "1", "-q:v", "4", str(path.with_suffix(".jpg"))], check=True)


def flashes(frames: np.ndarray, layout: Layout) -> float:
    """Most flashes in any second, on the whole room and on each third of its height."""
    lit = light(frames)
    height = 1.0 - layout.xy[:, 1] / 245.0
    zones = (height >= 0, height < 1 / 3, (height >= 1 / 3) & (height <= 2 / 3), height > 2 / 3)
    return max(flashes_per_second(lit[:, z].mean(axis=1), FPS) for z in zones)


def film(song: str, items: Sequence[Item], out: Path) -> None:
    layout = load_layout()
    mono = sound_of(song)
    shows: dict = {}
    for item in items:
        shows[item.code] = (find(item.code), item.spans)
        if item.against:
            shows[item.against] = (find(item.against), item.spans)
    done = perform(mono, shows)
    for item in items:
        result = done[item.code]
        rooms = [result["frames"]] if not item.against else [done[item.against]["frames"], result["frames"]]
        sound = np.concatenate([mono[int(a * SR) : int(b * SR)] for a, b in item.spans])
        write_clip(out / f"{item.code}.mp4", rooms, layout, sound)
        events, before = [], 0.0
        for a, b in item.spans:
            events += [(round(before + t - a, 2), text) for t, text in result["log"] if a <= t < b]
            before += b - a
        info = {**item._asdict(), "events": events, "flashes": flashes(result["frames"], layout),
                "taken": round(result["taken"], 3), "draw_ms": round(result["draw_ms"], 2)}
        (out / f"{item.code}.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        print(f"{item.code:28s} flashes {info['flashes']}  guard took {100 * info['taken']:.1f}%  {info['draw_ms']} ms  {events[:4]}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=REPO / "research" / "choreography" / "output" / "shows")
    parser.add_argument("--only", nargs="*", default=[])
    parser.add_argument("--song", default="")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    chosen = [i for i in PROGRAMME if (not args.only or i.code in args.only) and (not args.song or i.song == args.song)]
    for song in dict.fromkeys(i.song for i in chosen):
        film(song, [i for i in chosen if i.song == song], args.out)


if __name__ == "__main__":
    main()
