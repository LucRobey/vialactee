"""What the lamps show while a person checks the patch. Each picture is R, G, B per lamp.

It goes through the brightness limit, Blackout and the flash limit like all the light.
"""
import numpy as np

# The white LED gets what red, green and blue have in common: see wiring.py.
COLOURS = {"R": (255, 0, 0), "G": (0, 255, 0), "B": (0, 0, 255), "W": (255, 255, 255)}
SOFT_WHITE = (60, 60, 60)


def one_colour(letter):
    """Every lamp in one colour."""
    return lambda strips: np.tile(np.array(COLOURS[letter], np.float32), sum(strips))


def strip(output, first, lamps):
    """One strip in a soft white, its first lamp green and its last one red."""
    def picture(strips):
        shown = np.zeros((sum(strips), 3), np.float32)
        start = sum(strips[:output]) + first
        shown[start:start + lamps] = SOFT_WHITE
        shown[start + lamps - 1] = COLOURS["R"]
        shown[start] = COLOURS["G"]
        return shown.reshape(-1)
    return picture


def ends(output):
    """The first lamp of this output green, the last one red, all the others dark."""
    def picture(strips):
        lamps = np.zeros((sum(strips), 3), np.float32)
        start = sum(strips[:output])
        lamps[start + strips[output] - 1] = COLOURS["R"]
        lamps[start] = COLOURS["G"]
        return lamps.reshape(-1)
    return picture
