import secrets

import numpy as np

from hardware.Udp_Sender import Udp_Sender
from light_guard.pictures import GUARD_ADDRESS, pack


class Light_Guard_Sender(Udp_Sender):
    """
    One LED strip whose pictures go to Light Guard, the separate program that sends the light.

    All strips share one picture, so Light Guard never shows strips from two different moments.
    The panel messages (modes, transitions, analyzer) stay those of Udp_Sender.
    """

    def __init__(self, picture, start, nb_of_leds, is_last):
        super().__init__(*GUARD_ADDRESS, nb_of_leds)
        self._picture = picture
        self.data = picture[start:start + nb_of_leds]  # a view: writing here fills the picture
        self._is_last = is_last
        self._run = secrets.randbits(32)  # tells Light Guard that the app has started again
        self._number = 0

    def _send_pixels(self):
        # The display loop shows the strips in order, so the picture is ready with the last one.
        if not self._is_last:
            return
        self._number += 1
        try:
            for message in pack(self._run, self._number, self._picture.tobytes()):
                self.sock.sendto(message, GUARD_ADDRESS)
        except OSError:
            pass  # Light Guard holds the light and says that no picture comes


def create_strips(counts):
    """One strip per LED count, over a single shared picture."""
    picture = np.zeros((sum(counts), 3), dtype=np.uint8)
    starts = [sum(counts[:i]) for i in range(len(counts))]
    return tuple(
        Light_Guard_Sender(picture, start, count, is_last=(i == len(counts) - 1))
        for i, (start, count) in enumerate(zip(starts, counts))
    )
