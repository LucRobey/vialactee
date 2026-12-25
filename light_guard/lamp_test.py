"""The lamp test: red, green, blue, then one light that walks along the lamps.

It shows at a glance a wrong colour order, a wrong universe or a wrong output.
"""
import numpy as np

COLOUR_S = 3.0          # each of red, green and blue
LAMPS_PER_SECOND = 20   # slow enough to follow with the eyes
COLOURS = ("red", "green", "blue")


def moment(lamps, elapsed):
    """What the test shows: (colour number, None) or (None, lamp number). It repeats."""
    colours_s = COLOUR_S * len(COLOURS)
    elapsed %= colours_s + lamps / LAMPS_PER_SECOND
    if elapsed < colours_s:
        return int(elapsed / COLOUR_S), None
    return None, min(lamps - 1, int((elapsed - colours_s) * LAMPS_PER_SECOND))


def picture(lamps, elapsed):
    colours = np.zeros((lamps, 3), np.float32)
    colour, lamp = moment(lamps, elapsed)
    if lamp is None:
        colours[:, colour] = 255
    else:
        colours[lamp] = 255
    return colours.reshape(-1)


def describe(lamps, elapsed):
    colour, lamp = moment(lamps, elapsed)
    return COLOURS[colour] if lamp is None else "one light walks along the lamps"
