"""The controllers and the LEDs that the Sound and lamps page offers.

To add one, add a line here. The colour order of an LED is only where the check starts:
the check finds the real one, whoever corrects it.
"""
from dataclasses import dataclass

NUMBER_OF_LEDS = "Number of LEDs: as below"
SIMULATED = "simulated"
SIMULATED_IP = "127.0.0.2"      # on this computer: tools/simulated_strips.py answers there


@dataclass(frozen=True)
class Controller:
    name: str
    outputs: int
    most_per_output: int        # universes
    most: int                   # universes on the whole controller
    # What to choose on the controller's own page. Art-Net cannot do it for us.
    own_page: tuple
    # Universes kept for each output by default. 0: the next output follows at once.
    usual_per_output: int = 0
    help: str = ""
    numbering: int = 1          # Art-Net number of its first universe, when it is chosen: 0 or 1
    page_adds: int = 0          # the number on its own page is the Art-Net one, plus this


GENERAL = ("Input: Art-Net", "LED type: the one of your LEDs", NUMBER_OF_LEDS,
           "Colours and brightness: no correction",
           "When the signal stops: keep the last light, if it has this choice")

CONTROLLERS = {
    # The words are those of its manual. 6 universes per port need its firmware 6.
    # Seen on a real one (firmware 6.4): its page writes 1 for Art-Net 0, and both ports had 1 to 4.
    "nebula": Controller("MADRIX NEBULA", 2, 6, 12, (
        "Device Accepts Network Data From: Art-Net",
        "Output Protocol: the type of your LEDs",
        "Channel Order: 1-2-3-(4)",
        "Assigned Network Universes: as below. If both ports have the same ones, Port 2 repeats Port 1",
        "In Case Of Missing Network Data: Send The Last Received Frame Continually",
    ), 4, "The address of a new one is printed on its side. The computer needs an address in the same "
          "network, such as 10.0.0.1 with the mask 255.0.0.0.", numbering=0, page_adds=1),
    "pixlite": Controller("Advatek PixLite E4-S Mk3", 4, 24, 24, GENERAL),
    "eurolite": Controller("Eurolite DXT Pixel Node IV", 1, 4, 4, GENERAL),
    "other": Controller("Other Art-Net controller", 64, 32768, 32768, GENERAL),
    SIMULATED: Controller("Simulated lamps, no controller", 64, 32768, 32768, ()),
}

LEDS = {        # name, usual colour order
    "ws2812b": ("WS2812B", "GRB"),
    "ws2815": ("WS2815", "GRB"),
    "sk6812": ("SK6812", "GRB"),
    "sk6812w": ("SK6812 RGBW", "GRBW"),
    "apa102": ("APA102", "BGR"),
    "rgb": ("Other, RGB", "RGB"),
    "rgbw": ("Other, RGBW", "RGBW"),
}
