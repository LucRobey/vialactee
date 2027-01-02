"""The patch: which controller, which LEDs, and how many on each output.

Chosen on the Sound and lamps page of the app and kept in config/patch.json, on this computer only. It wins
over the same settings of config/light_guard.json.
"""
import ipaddress
import json
from dataclasses import asdict, dataclass, replace

from light_guard import artnet
from light_guard.patch_lists import CONTROLLERS, LEDS, SIMULATED, SIMULATED_IP
from light_guard.wiring import is_colour_order

FILE_NAME = "patch.json"        # beside light_guard.json
ANY_NUMBER = 1_000_000


class WrongPatch(Exception):
    """Its text is for the person who uses the page."""


@dataclass(frozen=True)
class Patch:
    controller: str
    controller_ip: str
    led: str
    lamps: tuple                # on each output
    colour_order: str
    numbering: int              # the number of the first universe: 1, or 0
    universes: tuple = None     # the first one of each output, or None for automatic

    def as_dict(self):
        return asdict(self)


def usual_patch(settings, strips):
    """The patch that says the same as config/light_guard.json."""
    settings = fit_settings(settings, strips)
    lamps = strips if settings.connected_lamps == "all" else settings.connected_lamps
    lamps = tuple(lamps) + (0,) * (len(strips) - len(lamps))
    first = settings.first_universe
    if isinstance(first, list):
        universes = tuple(first)
    elif first in (0, 1):
        universes = None
    else:
        universes = tuple(start for start, _ in _follow(lamps, first, settings.colour_order))
    controller = SIMULATED if settings.controller_ip == SIMULATED_IP else "other"
    return Patch(controller, settings.controller_ip,
                 "rgbw" if "W" in settings.colour_order else "rgb",
                 lamps, settings.colour_order, 0 if first == 0 else 1, universes)


def read_patch(values, strips):
    """A patch from the page or from the file. Raises WrongPatch."""
    try:
        patch = Patch(**values)
        patch = replace(patch, lamps=tuple(patch.lamps),
                        universes=None if patch.universes is None else tuple(patch.universes))
    except TypeError:
        raise WrongPatch("Not understood.") from None
    _check(patch, strips)
    return patch


def _check(patch, strips):
    def check(right, text):
        if not right:
            raise WrongPatch(text)

    check(isinstance(patch.controller, str) and patch.controller in CONTROLLERS,
          "Choose a controller.")
    check(isinstance(patch.led, str) and patch.led in LEDS, "Choose the type of the LEDs.")
    check(_is_controller_address(patch.controller_ip),
          "Press Search, or type the address of the controller in Deep settings. "
          "It looks like 192.168.1.20.")
    check(patch.controller != SIMULATED or patch.controller_ip == SIMULATED_IP,
          f"The address of the simulated lamps is {SIMULATED_IP}.")
    check(is_colour_order(patch.colour_order)
          and len(patch.colour_order) == len(LEDS[patch.led][1]),
          "The colour order does not fit these LEDs.")
    check(type(patch.numbering) is int and patch.numbering in (0, 1), "Not understood.")
    check(len(patch.lamps) == len(strips), "Not understood.")
    for output, (lamps, most) in enumerate(zip(patch.lamps, strips), 1):
        check(type(lamps) is int and 0 <= lamps <= most,
              f"Output {output}: between 0 and {most} LEDs.")
    check(any(patch.lamps), "Enter the number of LEDs on output 1.")

    controller = CONTROLLERS[patch.controller]
    for output, lamps in enumerate(patch.lamps, 1):
        check(not lamps or output <= controller.outputs,
              f"{controller.name} has {_count(controller.outputs, 'output')}: "
              f"put 0 LEDs on output {output}.")
        check(_universes(lamps, patch.colour_order) <= controller.most_per_output,
              f"{controller.name} takes at most "
              f"{controller.most_per_output * per_universe(patch.colour_order)} of these "
              f"LEDs on one output.")
    check(sum(_universes(lamps, patch.colour_order) for lamps in patch.lamps)
          <= controller.most, f"Too many LEDs for {controller.name}.")
    if patch.universes is not None:
        check(len(patch.universes) == len(strips)
              and all(type(number) is int for number in patch.universes), "Not understood.")
    try:
        artnet.patch(patch.lamps, first_universes(patch), len(patch.colour_order))
    except ValueError as error:
        raise WrongPatch(f"{error}.") from None


def _is_controller_address(text):
    try:
        address = ipaddress.IPv4Address(text)
    except ValueError:
        return False
    return isinstance(text, str) and not (address.is_multicast or address.is_reserved
                                          or address.is_unspecified)


def _count(number, word):
    return f"{number} {word}{'s' * (number != 1)}"


def per_universe(colour_order):
    return artnet.CHANNELS_PER_UNIVERSE // len(colour_order)


def _universes(lamps, colour_order):
    return -(-lamps // per_universe(colour_order))


def _follow(lamps, first, colour_order):
    """(first universe, how many) of each output, one right after the other."""
    for count in lamps:
        yield first, _universes(count, colour_order)
        first += _universes(count, colour_order)


def first_universes(patch):
    """The first universe of each output."""
    if patch.universes is not None:
        return list(patch.universes)
    controller = CONTROLLERS[patch.controller]
    usual = controller.usual_per_output
    if not usual:
        return [start for start, _ in _follow(patch.lamps, patch.numbering, patch.colour_order)]
    if max(_universes(lamps, patch.colour_order) for lamps in patch.lamps) > usual:
        usual = controller.most_per_output
    return [patch.numbering + usual * output for output in range(len(patch.lamps))]


def limits(patch):
    """What this controller takes, with these LEDs."""
    controller = CONTROLLERS[patch.controller]
    return {"controller": controller.name, "outputs": controller.outputs,
            "lamps": controller.most_per_output * per_universe(patch.colour_order)}


def table(patch):
    """What to write on the controller's own page: a line for each output in use."""
    return [{"output": output, "lamps": lamps, "first": first,
             "last": first + _universes(lamps, patch.colour_order) - 1}
            for output, (lamps, first) in enumerate(zip(patch.lamps, first_universes(patch)), 1)
            if lamps]


def with_patch(settings, patch):
    """The settings of Light Guard, with what this patch chooses."""
    return replace(settings, controller_ip=patch.controller_ip,
                   connected_lamps=list(patch.lamps), colour_order=patch.colour_order,
                   first_universe=first_universes(patch))


def saved_patch(file, strips):
    """The saved patch, or None if there is no file. Raises WrongPatch."""
    try:
        values = json.loads(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        raise WrongPatch(f"It cannot be read ({error}).") from None
    if not isinstance(values, dict):
        raise WrongPatch("Not understood.")
    lamps = values.get("lamps")
    if isinstance(lamps, list) and len(lamps) != len(strips):   # it was kept for another chandelier
        return fit(read_patch(values, [ANY_NUMBER] * len(lamps)), strips)
    return read_patch(values, strips)


# ---- another chandelier ----------------------------------------------------------

def fit_settings(settings, strips):
    """The settings of config/light_guard.json, when their lists are for other outputs."""
    first, connected = settings.first_universe, settings.connected_lamps
    if isinstance(first, list) and len(first) < len(strips):
        first = first[0] if first else 1
    if connected != "all" and (len(connected) > len(strips)
                               or any(lamps > most for lamps, most in zip(connected, strips))):
        connected = "all"
    return replace(settings, first_universe=first, connected_lamps=connected)


def fit(patch, strips, before=None):
    """The same controller with the lamps of another chandelier. Raises WrongPatch.

    An output whose strips did not change keeps its number of LEDs. The others get all of
    theirs, up to what the controller takes.
    """
    controller, before = CONTROLLERS[patch.controller], before or ()
    left, lamps = controller.most, []
    each = per_universe(patch.colour_order)
    for output, most in enumerate(strips):
        same = output < len(patch.lamps) and output < len(before) and before[output] == most
        universes = min(left, controller.most_per_output) if output < controller.outputs else 0
        lamps.append(min(patch.lamps[output] if same else most, universes * each))
        left -= _universes(lamps[-1], patch.colour_order)
    if not any(lamps):
        raise WrongPatch(f"{controller.name} has no LED: the strips are on outputs that it does not have.")
    fitted = replace(patch, lamps=tuple(lamps))
    try:
        _check(fitted, strips)
    except WrongPatch:          # its list of universes is too short, or two outputs share one
        fitted = replace(fitted, universes=None)
        _check(fitted, strips)
    return fitted


# ---- the check, with the eyes of a person ----------------------------------------

def order_seen(patch, seen):
    """The patch with the right colour order.

    The lamps showed the colours of `patch.colour_order` one by one, and `seen` is what
    the person saw each time. Whatever the controller changes too, this is what is left.
    """
    if (not isinstance(seen, str) or not is_colour_order(seen)
            or len(seen) != len(patch.colour_order)):
        raise WrongPatch("Two answers are the same. Look at the colours again.")
    return replace(patch, colour_order=seen)
