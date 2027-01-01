"""
research/choreography/candidates/Daylight_mode.py - the brighter the sound, the higher the sun climbs.
Lead: spectrum
Secondary: level

A thick glowing band at one height across the whole room. Its height and its colour (deep red, orange, gold, cyan)
follow how bright the sound is, slowly; its thickness follows the loudness. No flash: the calm mode of the family.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    brightness   fallback: the vertical centre of the spectrum
    loudness     fallback: the energy

A lab candidate: not registered, never runs on the installation. No array is created in run().
"""
import numpy as np

from research.choreography.kit import AutoRange, KitMode, follow

SKY = np.array([[190.0, 0.0, 20.0], [255.0, 70.0, 0.0], [255.0, 180.0, 10.0], [40.0, 235.0, 255.0]])


class Daylight_mode(KitMode):
    """Daylight: one slow sun. Lead: spectrum. Secondary: level."""

    IS_GLOBAL: bool = True
    LEAD: str = "spectrum"
    SECONDARY: tuple = ("level",)

    def setup(self) -> None:
        self._range = AutoRange(20.0, 0.12)
        self._smooth = -1.0
        self._sun = 0.4
        self._loud = 0.5
        self._ink = np.zeros(3)

    def draw(self, dt: float) -> None:
        ears = self.ears
        bright = ears.slot("brightness")
        if bright is None:
            bright = float(getattr(getattr(self.listener, "context", None), "vertical_center", 0.5) or 0.5)
        self._smooth = bright if self._smooth < 0.0 else follow(self._smooth, bright, 1.5, 1.5, dt)
        self._sun = follow(self._sun, self._range(self._smooth, dt), 1.5, 1.5, dt)
        self._loud = follow(self._loud, ears.level("loudness"), 1.0, 1.0, dt)
        place = 2.999 * self._sun
        k = int(place)
        for c in range(3):
            self._ink[c] = SKY[k, c] + (place - k) * (SKY[k + 1, c] - SKY[k, c])
        height = 0.06 + 0.88 * self._sun
        self.spot(self.alt, height, 0.09 + 0.16 * self._loud, self._ink, 0.95)
        self.spot(self.alt, height, 0.45, self._ink, 0.10)
