"""Put into the copy of the app that tools/rehearsal.py plays. Never used by the real app.

Main.py of the copy imports it first. It gives the app its music without a sound card, as if it
came from a USB input, and causes the failures that the rehearsal asks for by making a file.
"""
import json
import os
import threading
import time
import types
from pathlib import Path

import numpy as np

FOLDER = Path(os.environ["REHEARSAL_FOLDER"])
RATE, BLOCK = 44100, 1024
_asked = {}


def _note(what, **more):
    with open(FOLDER / "events.txt", "a", encoding="utf-8") as file:
        file.write(json.dumps({"time": time.time(), "what": what, **more}) + "\n")


def _look_for_orders():
    """A file named break or stuck is one failure. The files paused and unplugged last until they are removed."""
    while True:
        for name in ("break", "stuck"):
            try:
                kind = (FOLDER / name).read_text(encoding="utf-8")
                (FOLDER / name).unlink()
                _asked[name] = kind
            except OSError:
                pass
        for name in ("paused", "unplugged"):
            _asked[name] = (FOLDER / name).exists()
        time.sleep(0.05)


# ---- the music ------------------------------------------------------------------------

class Music(threading.Thread):
    """The songs one after the other, by the clock: they go on while the app is away.

    No daemon threads: Python crashes when it closes while a song is being read, and Light Guard counts that as a stop
    of the app. So Python waits for them, and they end when the program does."""

    active = True

    def __init__(self, callback):
        super().__init__(daemon=False)
        self._callback = callback
        self._songs = json.loads((FOLDER / "songs.json").read_text(encoding="utf-8"))
        self._stop_asked = False

    @property
    def silent_when_paused(self):
        return bool(_asked.get("paused"))

    def _place(self, now):
        """(song, sample) that plays at this moment."""
        since = (now - self._songs["begin"]) % sum(s["seconds"] for s in self._songs["songs"])
        for song in self._songs["songs"]:
            if since < song["seconds"]:
                return song["path"], int(since * RATE)
            since -= song["seconds"]
        return self._songs["songs"][0]["path"], 0

    def run(self):
        import soundfile
        def load(path):
            sounds[path] = soundfile.read(path, dtype="float32", always_2d=True)[0]

        def loading(path):
            thread = threading.Thread(target=load, args=(path,), daemon=False)
            thread.start()
            return thread

        playing, sound, sounds = None, None, {}
        paths = [song["path"] for song in self._songs["songs"]]
        times = types.SimpleNamespace(currentTime=0.0, inputBufferAdcTime=-BLOCK / RATE)
        while not self._ended():
            path, at = self._place(time.time())
            if path != playing:
                if path not in sounds:
                    loading(path).join()
                playing, sound = path, sounds.pop(path)
                sounds.clear()
                # The next one is read during this one, so that there is no silence between them.
                following = paths[(paths.index(path) + 1) % len(paths)]
                loading(following)
                _note("song", name=Path(path).stem)
                continue
            begin = time.perf_counter()
            for number, start in enumerate(range(at, len(sound) - BLOCK, BLOCK), 1):
                time.sleep(max(0.0, begin + number * BLOCK / RATE - time.perf_counter()))
                if _asked.get("unplugged"):
                    self.active = False
                    return
                if self._ended():
                    return
                if not _asked.get("paused"):
                    self._callback(sound[start:start + BLOCK, :2], BLOCK, times, None)
            time.sleep(BLOCK / RATE)

    def _ended(self):
        return self._stop_asked or not threading.main_thread().is_alive()

    def close(self):
        self._stop_asked = True


def _open_music(connector):
    if _asked.get("unplugged") or (FOLDER / "unplugged").exists():
        raise RuntimeError("The simulated sound input is unplugged")
    return Music(connector.audio_callback)


# ---- the failures ---------------------------------------------------------------------

def _error():
    raise RuntimeError("Broken for the rehearsal")


def _failing(kind, mode, buffer):
    def stuck():
        while True:
            pass

    def impossible_number():
        buffer[:] = np.full(buffer.shape, np.nan)

    def too_big():
        buffer[:] = 9000

    def wrong_size():
        mode.rgb_list = np.zeros((3, 3), np.int32)

    return {"stuck": stuck, "error": _error, "impossible number": impossible_number,
            "too big": too_big, "wrong size": wrong_size}[kind]


def install():
    import connectors.Local_Microphone as Local_Microphone
    from core.CalmLook import CalmLook
    from core.EffectGuard import SAFE_LIGHT, GuardedDrawing

    Local_Microphone.Local_Microphone._open_stream = _open_music
    Local_Microphone.Local_Microphone._refresh_devices = lambda self: None

    draw = GuardedDrawing._draw

    def draw_or_fail(self, mode, buffer):
        name = "stuck" if _asked.get("stuck") else "break"
        if not _asked.get(name) or getattr(mode, "name", "") == SAFE_LIGHT:
            return draw(self, mode, buffer)
        kind = _asked.pop(name)
        _note(name, kind=kind, effect=mode.name)
        mode.update = _failing(kind, mode, buffer)
        try:
            return draw(self, mode, buffer)
        finally:
            del mode.update

    advance = CalmLook.advance

    def advance_and_note(self, dt, heard):
        if not _asked.get("playing"):
            _asked["playing"] = True
            _note("playing")
        before = self.cover
        changed = advance(self, dt, heard)
        if before != self.cover and self.cover in (0.0, 1.0):
            _note("calm" if self.cover else "show")
        return changed

    GuardedDrawing._draw = draw_or_fail
    CalmLook.advance = advance_and_note
    threading.Thread(target=_look_for_orders, daemon=True).start()


install()
