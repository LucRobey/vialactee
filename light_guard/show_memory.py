"""What the show needs to come back the same after a stop.

A folder on this computer, written by the app and by Light Guard:

- `show.json`: what plays and the last scene of each chandelier (from the app), and the effects to leave out (from Light Guard).
- `running_effect`: the effect that is drawing right now. The app writes it in shared
  memory, so it can still be read after the app was stuck and killed.
- `guard.json`: the keys pressed in Light Guard. Written again all the time, so its age
  tells when Light Guard was last alive.

This file imports nothing from the app or from the rest of Light Guard: both use it.
"""
import json
import mmap
import os
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "show_memory"
RESTART_CODE = 3        # the app ends with it to be started again at once
NAME_BYTES = 64


def write(path, values):
    """All or nothing: a power cut never leaves half a file. Returns False if it failed."""
    unfinished = path.with_name(path.name + ".new")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(unfinished, "w", encoding="utf-8") as file:
            json.dump(values, file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(unfinished, path)
        return True
    except OSError:
        return False


def read(path):
    """What was saved, or {} if there is nothing good to read."""
    try:
        values = json.loads(path.read_text(encoding="utf-8"))
        return values if isinstance(values, dict) else {}
    except (OSError, ValueError):
        return {}


def show_file(folder):
    return Path(folder) / "show.json"


def left_out(folder):
    """The effects that must not play: they were stuck earlier in this show."""
    names = read(show_file(folder)).get("left_out", [])
    return [name for name in names if isinstance(name, str)] if isinstance(names, list) else []


def leave_out(folder, effect):
    """Only while the app is stopped, because the app writes this file too."""
    file = show_file(folder)
    return write(file, {**read(file), "left_out": sorted({*left_out(folder), effect})})


def forget(folder):
    for name in ("show.json", "running_effect", "guard.json"):
        try:
            (Path(folder) / name).unlink(missing_ok=True)
        except OSError:
            pass


def new_evening(folder):
    """The last scene of each chandelier and the Master stay. Everything else is forgotten: Blackout, Plain
    light, the light by hand, the place in the Cue List, the effects that were left out. A Master at 0 too,
    or the next evening would start in the dark."""
    show, keys = read(show_file(folder)), read(Path(folder) / "guard.json")
    forget(folder)
    if isinstance(show.get("scenes"), dict):
        write(show_file(folder), {"scenes": show["scenes"]})
    if keys.get("brightness"):
        write(Path(folder) / "guard.json", {"brightness": keys["brightness"]})


def age(path):
    """Seconds since this file was written."""
    try:
        return time.time() - path.stat().st_mtime
    except OSError:
        return float("inf")


class RunningEffect:
    """The app writes the name of an effect before it draws, and "" after."""

    def __init__(self, folder):
        path = Path(folder) / "running_effect"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(bytes(NAME_BYTES))
        with open(path, "r+b") as file:
            self._memory = mmap.mmap(file.fileno(), NAME_BYTES)

    def set(self, name):
        self._memory[:] = name.encode("utf-8")[:NAME_BYTES].ljust(NAME_BYTES, b"\0")

    def close(self):
        self._memory.close()


def running_effect(folder):
    """The effect that was drawing when the app stopped, or ""."""
    try:
        name = (Path(folder) / "running_effect").read_bytes()
        return name.rstrip(b"\0").decode("utf-8", "ignore")
    except OSError:
        return ""
