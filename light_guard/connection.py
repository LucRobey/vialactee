"""The lamps and the controller in use, and how to change them while the light goes on."""
import time

from light_guard import artnet
from light_guard.wiring import Wiring

CHANGE_EVERY_S = 0.5    # the flash limit cannot see a change of wiring: never many in a second


class Connection:
    """Raises ValueError for wrong settings and OSError if the network refuses."""

    def __init__(self, settings, strips, before=None):
        self.settings = settings
        self.wiring = Wiring(strips, settings.first_universe, settings.colour_order,
                             None if settings.connected_lamps == "all"
                             else settings.connected_lamps)
        send_from = settings.send_from
        if send_from == "auto":
            send_from = artnet.own_address_towards(settings.controller_ip)
        self.sender = artnet.Sender(
            settings.controller_ip, send_from, self.wiring.addresses,
            None if settings.sync_to == "nobody" else settings.sync_to,
            before.sender if before else None)

    def replace(self, before):
        """Take the place of another connection. The lamps it leaves go dark."""
        if self.settings.controller_ip == before.settings.controller_ip:
            self.sender.clear_after(before.wiring.addresses)
        else:
            before.sender.go_dark()
        if self.sender.sock is not before.sender.sock:
            before.sender.close()


class Changer:
    """Asked by the page, done by the thread that sends the light, between two pictures."""

    def __init__(self, strips):
        self._strips = strips
        self._last_change = float("-inf")

    def do(self, before, settings, light, check, strips=None):
        """`strips`: the lamps of the app on each output, when the chandelier changes.

        Returns the connection to use from now on. If it raises, nothing has changed."""
        connection = before
        strips = self._strips if strips is None else strips
        if settings != before.settings or strips != self._strips:
            connection = Connection(settings, strips, before)
            connection.replace(before)
            self._strips = strips
            light.change_lamps(connection.wiring.places_in(before.wiring))
            self._last_change = time.perf_counter()
        light.check = check(connection.wiring.connected_strips) if check else None
        return connection

    def must_wait(self, before, settings, now, strips=None):
        changes = settings != before.settings or strips not in (None, self._strips)
        return changes and now - self._last_change < CHANGE_EVERY_S
