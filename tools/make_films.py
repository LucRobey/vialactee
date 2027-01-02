"""
tools/make_films.py - The small moving pictures of the page Create: each effect, and each transition, on the chandelier "full".

    python tools/make_films.py

It plays 4 seconds of a song to the real effects, and the real transitions between two fixed looks, then writes
app/films/effects.png, app/films/transitions.png and app/films/films.js. Run it again when an effect or a transition is new or
looks different; tests/test_when_page.py says when one has no film. It takes less than a minute.

One row of a picture is one moment of one film, and one column is one point of the chandelier: the mean of 6 lamps.
"""
import importlib
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modes.Mode import Mode  # noqa: E402
from mood.api import create_mood_service  # noqa: E402
from research.choreography.feeds import FPS  # noqa: E402
from research.choreography.layout import load_layout  # noqa: E402
from research.choreography.playback import frame_shift, open_listener, play_tick  # noqa: E402
from research.choreography.render import screen_values  # noqa: E402
from research.choreography.shows.stage import Layer, Stage, load_song  # noqa: E402
from tools.choreography_probe import OfflineClock  # noqa: E402
from transitions.api import transition_places  # noqa: E402
from transitions.engine import apply_transition, set_room_bounds  # noqa: E402
from transitions.walk import TECHNIQUE as WALK  # noqa: E402

FOLDER = ROOT / "app" / "films"
SONG, START_S = "Boogie Wonderland.mp3", 80          # voice, chords, bass and drums, all at once
WARM_S = 12                     # an effect needs a moment before it looks as usual
EACH = 4                        # one picture out of 4: 15 a second
EFFECT_FRAMES, TRANSITION_FRAMES = 60, 44
LAMPS = 6                       # in one point
BLUE, ORANGE = (20, 110, 235), (250, 120, 30)


def points(layout):
    """(lamps of each point, where it is)."""
    lamps = [part for s in layout.segments for part in np.array_split(np.arange(s.offset, s.offset + s.size), round(s.size / LAMPS))]
    return lamps, [[round(float(v)) for v in layout.xy[part].mean(0)] for part in lamps]


def effect_films():
    """{effect: frames of raw lamp values}."""
    config = json.loads((ROOT / "config" / "modes.json").read_text(encoding="utf-8"))
    random.seed(42)
    np.random.seed(42)
    song, films = load_song(str(ROOT / "assets" / "musics" / "mp3_files" / SONG)), {}
    with OfflineClock() as clock:
        listener, mood = open_listener(0.0), create_mood_service(auto_scene=True)
        Mode.bind_mood_colors(mood.colors())
        stage = Stage(listener)
        layers = {m["name"]: Layer(stage, getattr(importlib.import_module(f"modes.{m['module']}"), m["class"]))
                  for kind in ("standard_modes", "global_modes") for m in config[kind]}
        films = {name: [] for name in layers}
        lead, first = frame_shift(0.0), int(START_S * FPS)
        for tick in range(first + EFFECT_FRAMES * EACH):
            play_tick(listener, song, tick + lead, clock, 0.0)
            scene = getattr(listener.context, "scene", None)
            mood.update(1 / FPS, str(getattr(scene, "value", scene)) if scene is not None else None)
            Mode.bind_mood_modifiers(mood.modifiers())
            if tick < first - WARM_S * FPS:
                continue
            for name, layer in layers.items():
                frame = layer.draw()
                if tick >= first and tick % EACH == 0:
                    films[name].append(np.clip(frame, 0, 255).astype(np.uint8).copy())
    return {name: screen_values(np.array(frames)) for name, frames in films.items()}


def transition_films(layout):
    """{transition: frames}, from a blue look to an orange one."""
    low, high = layout.xy.min(0), layout.xy.max(0)
    set_room_bounds(*(float(v) for v in high - low))
    along = np.concatenate([np.linspace(0, 1, s.size) for s in layout.segments])
    before = np.array(BLUE) * (0.25 + 0.75 * np.sin(along * 9) ** 2)[:, None]
    after = np.array(ORANGE) * (0.35 + 0.65 * np.cos(along * 5) ** 2)[:, None]
    around = sorted(range(len(layout.segments)), key=lambda i: layout.xy[layout.segments[i].offset].tolist())
    np.random.seed(1)
    films = {}
    for name in transition_places():
        frames = []
        for moment in range(TRANSITION_FRAMES):
            progress, lamps = float(np.clip((moment - 6) / 30, 0, 1)), before.astype(np.int32)
            for number, strip in enumerate(layout.segments):
                part, here = slice(strip.offset, strip.offset + strip.size), progress
                if name == WALK:        # one strip after the other, each with a quick fade
                    here = float(np.clip(progress * (len(around) + 1) - around.index(number), 0, 1))
                out = lamps[part].copy()
                if here > 0:
                    apply_transition(out, after[part].astype(np.int32), here, "fade_in_out" if name == WALK else name, layout.xy[part])
                lamps[part] = out
            frames.append(np.clip(lamps, 0, 255))
        films[name] = np.array(frames)
    return films


def save(films, lamps, file):
    rows = [np.stack([frames[:, part].mean(1) for part in lamps], 1) for frames in films.values()]
    Image.fromarray(np.concatenate(rows).round().astype(np.uint8)).save(file, "PNG", optimize=True)
    print(f"{file.name}: {len(films)} films, {file.stat().st_size // 1000} kB")


def main():
    layout = load_layout()
    lamps, places = points(layout)
    FOLDER.mkdir(exist_ok=True)
    effects, transitions = effect_films(), transition_films(layout)
    save(effects, lamps, FOLDER / "effects.png")
    save(transitions, lamps, FOLDER / "transitions.png")

    def line(value):
        return json.dumps(value, separators=(",", ":"), ensure_ascii=False)

    (FOLDER / "films.js").write_text(
        "/* Written by tools/make_films.py: what the pictures hold, and where each point is. */\n"
        f"export const POINTS = {line(places)};\n"
        f"export const EFFECTS = {{frames: {EFFECT_FRAMES}, names: {line(list(effects))}}};\n"
        f"export const TRANSITIONS = {{frames: {TRANSITION_FRAMES}, names: {line(list(transitions))}}};\n", encoding="utf-8")


if __name__ == "__main__":
    main()
