"""What the Patch page can see and do.

A patch is first tried on the lamps, and only written on the disk when the person keeps
it. Until then, Cancel, a lost phone or a restart bring the old one back.
"""
import threading
import time

from light_guard import patch_check, search, show_memory
from light_guard.lamp_patch import (WrongPatch, order_seen, read_patch, table, usual_patch,
                                    with_patch)
from light_guard.patch_lists import CONTROLLERS, LEDS

PHONE_LOST_S = 180.0    # long enough to walk to the lamps with a sleeping phone


class PatchDesk:
    def __init__(self, guard, light, settings, strips, file, saved=None):
        """`settings` are those of config/light_guard.json, `saved` the patch in use."""
        self._guard = guard
        self._light = light
        self._settings = settings
        self._strips = strips
        self._file = file
        self._in_file = saved is not None
        self._saved = saved or usual_patch(settings, strips)
        self._trying = None
        self._heard = 0.0
        self._lock = threading.RLock()
        self._searching = threading.Lock()

    def lists(self):
        """What never changes: asked once by the page."""
        return {
            "controllers": {key: {"name": c.name, "own_page": c.own_page, "help": c.help}
                            for key, c in CONTROLLERS.items()},
            "leds": {key: {"name": name, "colour_order": order}
                     for key, (name, order) in LEDS.items()},
            "most": self._strips,
        }

    def state(self):
        with self._lock:
            self._heard = time.perf_counter()
            patch = self._trying or self._saved
            light = self._light
            return {"patch": patch.as_dict(), "saved": self._in_file,
                    "trying": self._trying is not None, "table": table(patch),
                    "lamps": self._guard.lamps_answer(time.perf_counter()),
                    "blackout": light.blackout, "master": light.brightness}

    def do(self, wish):
        """Returns the answer for the page, with `why_not` when it is not done."""
        if not isinstance(wish, dict):
            return {"why_not": "Not understood."}
        if wish == {"search": True}:
            return self._search()
        try:
            with self._lock:
                self._heard = time.perf_counter()
                answer = self._do(**wish)
                return {"why_not": "", **answer, "state": self.state()}
        except WrongPatch as error:
            return {"why_not": str(error), "state": self.state()}
        except TypeError:
            return {"why_not": "Not understood.", "state": self.state()}

    def _do(self, action, patch=None, show=None, seen=None):
        if action == "cancel":
            self._go_back()
            return {}
        patch = read_patch(patch, self._strips)
        if action == "look":        # what to write on the controller's own page
            return {"table": table(patch), "patch": patch.as_dict()}
        if action == "colours":
            return {"patch": order_seen(patch, seen).as_dict()}
        if action == "try":
            self._use(patch, self._picture(patch, show))
            self._trying = patch
        elif action == "keep":
            self._keep(patch)
        else:
            raise WrongPatch("Not understood.")
        return {}

    def _picture(self, patch, show):
        """`show` is the letter of a colour, or the number of an output (the first is 0)."""
        if isinstance(show, str) and show in tuple(patch.colour_order):
            return patch_check.one_colour(show)
        if type(show) is int and 0 <= show < len(patch.lamps) and patch.lamps[show]:
            return patch_check.ends(show)
        raise WrongPatch("Not understood.")

    def _use(self, patch, check=None):
        why_not = self._guard.change(with_patch(self._settings, patch), check)
        if why_not:
            raise WrongPatch(why_not)

    def _keep(self, patch):
        self._use(patch)
        if not show_memory.write(self._file, patch.as_dict()):
            self._use(self._saved)
            self._trying = None
            raise WrongPatch("It cannot be saved on this computer: is the disk full?")
        self._saved, self._trying, self._in_file = patch, None, True

    def _go_back(self):
        if self._trying is None and self._light.check is None:
            return
        self._use(self._saved)
        self._trying = None

    def forget_lost_phone(self):
        """Called again and again: a check must not stay on the lamps for ever."""
        with self._lock:
            if self._trying and time.perf_counter() - self._heard > PHONE_LOST_S:
                try:
                    self._go_back()
                except WrongPatch:      # tried again at the next call
                    pass

    def _search(self):
        if not self._searching.acquire(blocking=False):
            return {"why_not": "The search is already running."}
        try:
            found = search.search(self._guard.sender)
        finally:
            self._searching.release()
        return {"why_not": "", "found": [
            {"address": address, "name": name or "Art-Net controller",
             "controller": "nebula" if "nebula" in name.lower() else
                           "pixlite" if "pixlite" in name.lower() else None}
            for address, name in sorted(found.items())]}
