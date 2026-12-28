"""The full app: its pages (folder `app`), the real light for them, and the way to the engine.

Light Guard serves it, so it stays open while the engine starts again. What it asks to the
engine goes unchanged to connectors/App_Door.py, only after the PIN.
"""
import http.client
import json
import time
from pathlib import Path

from config.Configuration_manager import resolve_segments_file_path

FOLDER = Path(__file__).resolve().parents[1] / "app"
KINDS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8", ".woff2": "font/woff2",
         ".svg": "image/svg+xml"}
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
    path = resolve_segments_file_path({"hardware_profile": profile})
    segments = json.loads(Path(path).read_text(encoding="utf-8"))
    places, output = [], 1
    while f"segs_{output}" in segments:
        places += [{"id": strip["id"], "output": output, "lamps": strip["size"],
                    "x": strip["start"]["x"], "y": strip["start"]["y"],
                    "dx": strip["step"]["x"], "dy": strip["step"]["y"]}
                   for strip in segments[f"segs_{output}"]]
        output += 1
    return places


class FullApp:
    """What the page server needs. `guard` has whole_picture()."""

    def __init__(self, guard, strips, engine=ENGINE_ADDRESS):
        self._guard = guard
        self._strips = strips
        self._engine = engine

    def strips(self):
        return self._strips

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
