"""Keeps what the keys chose, so that Light Guard comes back the same after a fault."""
from light_guard import show_memory

SAVE_EVERY_S = 10.0     # written again even without a change: it is the sign of life
SAME_SHOW_S = 300.0     # after a longer absence, it is a new evening: show_memory.new_evening


class KeysMemory:
    def __init__(self, folder, light):
        self._file = folder / "guard.json"
        self._light = light
        self._saved = None
        self._saved_at = float("-inf")
        self.came_back = show_memory.age(self._file) < SAME_SHOW_S
        if not self.came_back:
            show_memory.new_evening(folder)
        self._restore(show_memory.read(self._file))

    def _restore(self, values):
        light = self._light
        light.blackout = values.get("blackout") is True
        light.plain_pressed = values.get("plain_light") is True
        if type(values.get("brightness")) is int:
            light.set_brightness(values["brightness"])

    def save(self, now):
        light = self._light
        values = {"blackout": light.blackout, "plain_light": light.plain_pressed,
                  "brightness": light.brightness}
        if values != self._saved or now - self._saved_at > SAVE_EVERY_S:
            show_memory.write(self._file, values)
            self._saved, self._saved_at = values, now
