"""Follows the chandelier that is open in the app, while the light goes on.

The engine and the Chandelier page only write files (config/chandeliers.py). Light Guard looks
at them twice a second: when the strips change, it changes its lamps, the preview and the patch.
The engine starts itself again at the same moment.
"""
import time

from config import chandeliers
from light_guard.full_app import strip_places
from light_guard.lamp_patch import WrongPatch
from light_guard.settings import strip_sizes

LOOK_EVERY_S = 0.5


class Chandelier:
    def __init__(self, fixed=None):
        """`fixed` is the one given with --profile: the open one is then ignored."""
        self._fixed = fixed
        self._next_look = 0.0
        self._read()

    def _read(self):
        self._seen = self._stamp()
        self.places = strip_places(self._seen[0])
        self.sizes = strip_sizes(self._seen[0])

    def _stamp(self):
        """The id of the open one first, then the dates of its files."""
        return chandeliers.stamp({"hardware_profile": self._fixed or chandeliers.open_id()})

    def follow(self, patch_desk, full_app, keeper):
        """Called again and again. Returns what to tell in the window, or ""."""
        now = time.perf_counter()
        if now < self._next_look:
            return ""
        self._next_look = now + LOOK_EVERY_S
        if self._stamp() == self._seen:
            return ""
        before = self.places, self.sizes
        self._read()
        if (self.places, self.sizes) == before:
            return ""
        if keeper:              # its first picture may take as long as at the start
            keeper.wait_for_new_app()
        full_app.change_strips(self.places)
        if self.sizes == before[1]:
            return ""
        try:
            patch_desk.change_strips(self.sizes)
        except WrongPatch as error:
            return f"THE LAMPS DO NOT FOLLOW THE NEW DRAWING: {error}"
        return f"The chandelier has changed: {sum(self.sizes)} LEDs on {len(self.sizes)} outputs."
