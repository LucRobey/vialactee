"""Decides what the lamps show at each moment. Knows nothing of the network."""
import numpy as np

from light_guard import lamp_test
from light_guard.flash_limit import FlashLimit

HOLD_S = 2.0            # the last picture stays this long when the app stops
FADE_TO_PLAIN_S = 3.0   # then it fades to plain light
SHORT_FADE_S = 1.0      # plain light key, and back to the show


class Light:
    """Order: check of the patch, lamp test, picture or plain light, then brightness, Blackout, flash limit.

    Times are seconds from any steady clock.
    """

    def __init__(self, lamps, plain_light, brightness, brightness_limit):
        self.brightness_limit = brightness_limit
        self.brightness = 0
        self.set_brightness(brightness)
        self.blackout = False
        self.plain_pressed = False
        self.testing = False
        self.check = None       # what the Sound and lamps page wants to show, or None
        self._test_start = None
        self._plain_light = np.array(plain_light, np.float32)
        self._plain = np.tile(self._plain_light, lamps)
        self._picture = self._plain.copy()
        self._picture_time = None
        self._show = 0.0        # 0 is plain light, 1 is the app's picture
        self._last_time = None
        self._flash_limit = FlashLimit(lamps)

    def change_lamps(self, places):
        """Other lamps from now on. `places` says where each one was before, or -1."""
        picture = self._picture.reshape(-1, 3)
        self._plain = np.tile(self._plain_light, len(places))
        self._picture = np.where((places >= 0)[:, None], picture[places],
                                 self._plain_light).reshape(-1)
        self._flash_limit.change_lamps(places)
        self.check = None

    def set_brightness(self, percent):
        """The only brightness of the installation, never above its limit."""
        self.brightness = max(0, min(self.brightness_limit, percent))

    def press_plain(self, on):
        """Asking for plain light is asking to see it: it ends Blackout."""
        self.plain_pressed = on
        if on:
            self.blackout = False

    def new_picture(self, colours, now):
        self._picture[:] = np.frombuffer(colours, np.uint8)
        self._picture_time = now

    def last_picture(self):
        """The moment of the last picture of the app, or None."""
        return self._picture_time

    def app_is_playing(self, now):
        return self._picture_time is not None and now - self._picture_time <= HOLD_S

    def at(self, now):
        """The bytes to send: R, G, B for each lamp."""
        elapsed = 0.0 if self._last_time is None else max(0.0, now - self._last_time)
        self._last_time = now
        playing = self.app_is_playing(now)
        if playing and not self.plain_pressed:
            self._show = min(1.0, self._show + elapsed / SHORT_FADE_S)
        else:
            fade = SHORT_FADE_S if self.plain_pressed else FADE_TO_PLAIN_S
            self._show = max(0.0, self._show - elapsed / fade)

        if self.check is not None:
            mixed = self.check
        elif self.testing:
            if self._test_start is None:
                self._test_start = now
            mixed = lamp_test.picture(len(self._plain) // 3, now - self._test_start)
        else:
            self._test_start = None
            mixed = self._picture * self._show + self._plain * (1.0 - self._show)
        share = self.brightness / 100
        light = np.zeros_like(self._plain) if self.blackout else mixed * np.float32(share)
        light = self._flash_limit.limit(light, now, 255 * share)
        # Cutting the decimals, instead of rounding, never passes the limit.
        return light.astype(np.uint8).tobytes()

    def describe(self, now):
        """What the lamps do, in one word for the screen."""
        if self.blackout:
            return "BLACKOUT"
        if self.check is not None:
            return "LAMP CHECK"
        if self.testing:
            return "LAMP TEST: " + lamp_test.describe(
                len(self._plain) // 3, now - (self._test_start or now))
        if self.plain_pressed:
            return "PLAIN LIGHT (key)"
        if self.app_is_playing(now):
            return "SHOW"
        return "PLAIN LIGHT (no picture from the app)"
