"""What the LED output of the Sound and lamps page can see and do.

A patch is first tried on the lamps, and only written on the disk when the person keeps
it. Until then, Cancel, a lost phone or a restart bring the old one back. Several screens can
have the page open: only the one that does the check keeps it alive.
"""
import threading
import time

from light_guard import patch_check, search, show_memory
from light_guard.lamp_patch import (WrongPatch, fit, limits, order_seen, per_universe, read_patch,
                                    table, usual_patch, with_patch)
from light_guard.patch_lists import CONTROLLERS, LEDS, SIMULATED, SIMULATED_IP

PHONE_LOST_S = 180.0    # long enough to walk to the lamps with a sleeping phone
STRIP_SHOWN_S = 6.0     # from the Chandelier page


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
        self._shown_until = None    # one strip is lit for the Chandelier page
        self._lock = threading.RLock()
        self._searching = threading.Lock()

    def lists(self):
        """What never changes: asked once by the page."""
        return {
            "controllers": {key: {"name": c.name, "own_page": c.own_page, "help": c.help,
                                  "outputs": c.outputs, "numbering": c.numbering, "page_adds": c.page_adds,
                                  "address": SIMULATED_IP if key == SIMULATED else None}
                            for key, c in CONTROLLERS.items()},
            "leds": {key: {"name": name, "colour_order": order}
                     for key, (name, order) in LEDS.items()},
            "per_output": {key: {led: c.most_per_output * per_universe(order)
                                 for led, (_, order) in LEDS.items()}
                           for key, c in CONTROLLERS.items()},
        }

    @property
    def simulated(self):
        return self._saved.controller == SIMULATED

    def state(self):
        with self._lock:
            patch = self._trying or self._saved
            light = self._light
            return {"patch": patch.as_dict(), "kept": self._saved.as_dict(),
                    "saved": self._in_file, "most": self._strips,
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
                if wish.get("action") in ("here", "try", "colours"):
                    self._heard = time.perf_counter()
                answer = self._do(**wish)
                return {"why_not": "", **answer, "state": self.state()}
        except WrongPatch as error:
            return {"why_not": str(error), "state": self.state()}
        except TypeError:
            return {"why_not": "Not understood.", "state": self.state()}

    def _do(self, action, patch=None, show=None, seen=None):
        if action == "here":        # the screen that does the check is still there
            return {}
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

    def _use(self, patch, check=None, strips=None):
        why_not = self._guard.change(with_patch(self._settings, patch), check, strips)
        if why_not:
            raise WrongPatch(why_not)
        self._shown_until = None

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
            lost = self._trying and time.perf_counter() - self._heard > PHONE_LOST_S
            if lost or self._shown_until and time.perf_counter() > self._shown_until:
                try:
                    self._go_back()
                except WrongPatch:      # tried again at the next call
                    pass

    # ---- for the Chandelier page ---------------------------------------------------

    def limits(self):
        return limits(self._trying or self._saved)

    def show_strip(self, output, first, lamps):
        """Light one strip alone for a few seconds. Returns why not, or ""."""
        with self._lock:
            if self._trying:
                return "The page 'Sound and lamps' is checking the lamps. Finish there first."
            lamps = min(lamps, self._saved.lamps[output - 1] - first)
            if lamps < 1:
                return "These LEDs are not connected. Look at the page 'Sound and lamps'."
            try:
                self._use(self._saved, patch_check.strip(output - 1, first, lamps))
            except WrongPatch as error:
                return str(error)
            self._shown_until = time.perf_counter() + STRIP_SHOWN_S
            return ""

    def change_strips(self, strips):
        """Another chandelier, or other strips on this one. Raises WrongPatch: then nothing changed."""
        with self._lock:
            patch = (fit(self._saved, strips, self._strips) if self._in_file
                     else usual_patch(self._settings, strips))
            self._use(patch, strips=strips)
            self._strips, self._saved, self._trying = strips, patch, None
            if self._in_file:
                show_memory.write(self._file, patch.as_dict())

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
