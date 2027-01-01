"""From the lamps of the app to the bytes of the controller.

The only place that knows how the lamps are connected: how many on each output,
the order of the colours, and the numbers of the universes.
"""
import numpy as np

from light_guard import artnet

RGB = "RGB"
MOST_LAMPS = 10_000_000       # on one output: more than anybody can connect


def is_colour_order(text):
    return isinstance(text, str) and sorted(text) in (sorted("RGB"), sorted("RGBW"))


class Wiring:
    """`strips` is the number of lamps of the app on each output.

    `connected` is how many of them really exist, from the start of each output,
    or None for all. The others are left out before anything else.
    """

    def __init__(self, strips, first_universe, colour_order=RGB, connected=None):
        connected = strips if connected is None else connected
        if len(connected) > len(strips) or any(
                real > lamps for real, lamps in zip(connected, strips)):
            raise ValueError(f"connected_lamps is {list(connected)}, but the outputs "
                             f"of this chandelier have {list(strips)} lamps")
        self.connected_strips = tuple(connected)
        self.lamps = sum(connected)
        if not self.lamps:
            raise ValueError("connected_lamps must name at least one lamp")
        self.addresses = artnet.patch(connected, first_universe, len(colour_order))
        starts = np.cumsum([0, *strips])
        self._kept = np.concatenate([np.arange(start, start + real)
                                     for start, real in zip(starts, connected)])
        self._all_lamps = sum(strips)
        # The same lamp of the same output, whatever the chandelier.
        self._names = np.concatenate([output * MOST_LAMPS + np.arange(real)
                                      for output, real in enumerate(connected)])
        self._has_white = "W" in colour_order
        self._order = ["RGBW".index(colour) for colour in colour_order]

    def places_in(self, before):
        """For each lamp, its place among the lamps of another wiring, or -1."""
        places = np.searchsorted(before._names, self._names).clip(max=before.lamps - 1)
        return np.where(before._names[places] == self._names, places, -1)

    def connected(self, picture):
        """The colours of the connected lamps, from a whole picture of the app."""
        return np.frombuffer(picture, np.uint8).reshape(-1, 3)[self._kept].reshape(-1)

    def whole(self, light):
        """The opposite of `connected`: a lamp that is not connected is black."""
        picture = np.zeros((self._all_lamps, 3), np.uint8)
        picture[self._kept] = np.frombuffer(light, np.uint8).reshape(-1, 3)
        return picture.tobytes()

    def to_controller(self, light):
        """`light` is R, G, B for each connected lamp."""
        lamps = np.frombuffer(light, np.uint8).reshape(-1, 3)
        if self._has_white:
            # The white part goes to the white LED instead of the three others,
            # so a lamp is never brighter than the picture asked.
            white = lamps.min(axis=1, keepdims=True)
            lamps = np.hstack([lamps - white, white])
        return lamps[:, self._order].tobytes()
