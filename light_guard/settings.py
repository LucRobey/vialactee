"""Reads config/light_guard.json and refuses to start on a wrong value."""
import ipaddress
import json
from dataclasses import dataclass
from pathlib import Path

from config.Configuration_manager import resolve_segments_file_path
from light_guard.wiring import is_colour_order

FILE = Path(__file__).resolve().parents[1] / "config" / "light_guard.json"


class WrongSettings(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    controller_ip: str
    send_from: str          # "auto", or the address of one network card
    first_universe: object      # a number, or a list with the first one of each output
    connected_lamps: object     # "all", or a list with the lamps on each output
    colour_order: str
    sync_to: str            # "nobody", or an address
    brightness: int
    brightness_limit: int
    plain_light: tuple
    page_port: int          # the page for the phone


def read_settings(path=FILE):
    try:
        values = json.loads(Path(path).read_text(encoding="utf-8"))
        settings = Settings(**values)
    except (OSError, ValueError, TypeError) as error:
        raise WrongSettings(f"{path}: {error}") from error

    def check(right, text):
        if not right:
            raise WrongSettings(f"{path}: {text}")

    def whole(value, low, high):
        return type(value) is int and low <= value <= high

    for name, word in (("controller_ip", None), ("send_from", "auto"),
                       ("sync_to", "nobody")):
        value = getattr(settings, name)
        if value == word:
            continue
        try:
            ipaddress.IPv4Address(value)
        except ValueError:
            check(False, f"{name} is not an address such as 192.168.1.20")
    first = settings.first_universe
    check(all(whole(number, 0, 32767) for number in (first if isinstance(first, list)
                                                     else [first])),
          "first_universe must be between 0 and 32767, or a list with the first one of "
          "each output, such as [1, 5]")
    connected = settings.connected_lamps
    check(connected == "all" or isinstance(connected, list)
          and all(whole(lamps, 0, 100_000) for lamps in connected),
          'connected_lamps must be "all" or the lamps on each output, such as [180]')
    check(is_colour_order(settings.colour_order),
          "colour_order must be the letters R, G, B in any order, with W if the "
          "lamps have white")
    for name in ("brightness", "brightness_limit"):
        check(whole(getattr(settings, name), 0, 100), f"{name} must be between 0 and 100")
    check(whole(settings.page_port, 1024, 65535), "page_port must be between 1024 and 65535")
    plain = settings.plain_light
    check(isinstance(plain, list) and len(plain) == 3
          and all(whole(value, 0, 255) for value in plain),
          "plain_light must be three numbers between 0 and 255")
    return settings


def strip_sizes(profile):
    """Lamps on each output, from the description of the chandelier."""
    path = resolve_segments_file_path({"hardware_profile": profile})
    segments = json.loads(Path(path).read_text(encoding="utf-8"))
    strips = []
    while f"segs_{len(strips) + 1}" in segments:
        strips.append(sum(s["size"] for s in segments[f"segs_{len(strips) + 1}"]))
    return strips
