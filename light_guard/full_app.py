"""The full app: its pages (folder `app`), the real light for them, and the way to the engine.

Light Guard serves it, so it stays open while the engine starts again. What it asks to the
engine goes unchanged to connectors/App_Door.py, only after the PIN.
"""
import http.client
import json
import time
from pathlib import Path

from config.chandeliers import load_layout, strips_of

FOLDER = Path(__file__).resolve().parents[1] / "app"
KINDS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8", ".woff2": "font/woff2",
         ".svg": "image/svg+xml", ".png": "image/png"}
ENGINE_ADDRESS = ("127.0.0.1", 9012)
ENGINE_WITHIN_S = 2.0
BIGGEST_REQUEST = 2_000_000     # a whole setup, with room to spare
NO_ANSWER = json.dumps({"applied": False, "message": "The engine does not answer."}).encode()


def page_file(path):
    """(content, type) of a file of the app, or None. Only what is really in its folder."""
    file = (FOLDER / (path or "index.html")).resolve()
    if not file.is_relative_to(FOLDER) or file.suffix not in KINDS or not file.is_file():
        return None
    return file.read_bytes(), KINDS[file.suffix]


def strip_places(profile):
    """Where each strip is, in the order of the lamps of the picture. y grows downward."""
    return [{"id": strip["id"], "output": output, "lamps": strip["size"],
             "x": strip["start"]["x"], "y": strip["start"]["y"],
             "dx": strip["step"]["x"], "dy": strip["step"]["y"]}
            for output, strip in strips_of(load_layout({"hardware_profile": profile}))]


class FullApp:
    """What the page server needs. `guard` has whole_picture()."""

    def __init__(self, guard, strips, patch_desk=None, engine=ENGINE_ADDRESS):
        self._guard = guard
        self._strips = strips
        self._patch_desk = patch_desk
        self._engine = engine

    def strips(self):
        return self._strips

    def change_strips(self, strips):
        self._strips = strips

    def limits(self):
        """What the controller of the Sound and lamps page takes."""
        return self._patch_desk.limits()

    def show(self, wish):
        """Light one strip alone, from {"strip": its id}. Returns why not, or ""."""
        first = {}          # the next LED on each output
        for strip in self._strips:
            start = first.get(strip["output"], 0)
            if isinstance(wish, dict) and strip["id"] == wish.get("strip"):
                return self._patch_desk.show_strip(strip["output"], start, strip["lamps"])
            first[strip["output"]] = start + strip["lamps"]
        return "This strip is not saved yet."

    def picture(self):
        """R, G, B for each lamp of the strips, as sent. A lamp that is not connected is black."""
        return self._guard.whole_picture()

    def ask_engine(self, method, path, body=None):
        """(code, JSON bytes). 503 when the engine is stopped or stuck."""
        line = http.client.HTTPConnection(*self._engine, timeout=ENGINE_WITHIN_S)
        try:
            line.request(method, path, body, {"Content-Type": "application/json",
                                              "X-Sent": str(time.time())})
            answer = line.getresponse()
            return answer.status, answer.read()
        except (OSError, http.client.HTTPException, ValueError):
            return 503, NO_ANSWER
        finally:
            line.close()
