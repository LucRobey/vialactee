"""
core/EffectGuard.py - A broken effect cannot stop the show.

An effect is broken when it raises an error, computes an impossible number (NaN or infinity), draws a
value outside 0..255, or draws on a list of its own (often of the wrong size). Its segment then plays the
Safe Light, starting from the last good picture, and the effect is left out until the program restarts.
The other segments never notice.

- BrokenEffects:  the effects left out, one object shared by every segment.
- SafeLight:      a steady, dim light in the mood's first colour. Uses no music, so it has nothing to fail on.
- GuardedDrawing: what core/Segment.py inherits to call its effects safely.
- StepGuard:      the same promise for the other steps of a frame (listener, mood, transitions, connector).

An effect that never returns cannot be caught here. Light Guard, a second program, starts the app again
without it (core/ShowKeeper.py).
"""
import logging
import time
from typing import Any, Dict, Iterable, List, Optional, Tuple

import numpy as np

from modes.Mode import Mode
from transitions.api import LayerSpec

logger = logging.getLogger("EffectGuard")

SAFE_LIGHT = "Safe Light"
OFF = "Off"             # a zone that a scene keeps dark
HIDDEN = (SAFE_LIGHT, OFF)      # never offered, never drawn at random
SAFE_LEVEL = 0.35       # share of the mood colour's full light
SAFE_GLIDE = 0.10       # share of the way covered each frame: about one second at 30 FPS
REPEAT_LOG_S = 10.0     # a failure that comes back every frame is written this often


def _describe(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


class _NobodyAsks:
    """Stands where Light Guard does not follow which effect is drawing (see core/ShowKeeper.py)."""

    def set(self, name: str) -> None:
        pass


class BrokenEffects:
    """The effects left out of the show, and why."""

    def __init__(self) -> None:
        self.reasons: Dict[str, str] = {}
        self.changed: bool = False                      # the transition sector does not know yet
        self._pinned: Dict[str, Tuple[str, ...]] = {}   # {segment id: broken effects its layer still names}
        self._offer_all: bool = False
        self.running: Any = _NobodyAsks()               # told the effect that is working, "" when it is done
        self._decks: List["BrokenEffects"] = [self]

    def __contains__(self, name: Any) -> bool:
        return name in self.reasons

    def add(self, name: str, segment_name: str, reason: str) -> None:
        if name in self.reasons:
            return
        self.reasons[name] = reason
        for deck in self._decks:
            deck.changed = True
        logger.error("Effect '%s' broke on %s and is left out until restart. %s", name, segment_name, reason)

    def for_another_deck(self) -> "BrokenEffects":
        """The same effects are left out there, but its transition sector is told on its own."""
        other = BrokenEffects()
        other.reasons, other._decks = self.reasons, self._decks
        self._decks.append(other)
        return other

    def tell_running(self, listener: Any) -> None:
        """On every deck, tell this one which effect is working."""
        for deck in self._decks:
            deck.running = listener

    def healthy(self, names: Iterable[str]) -> Tuple[str, ...]:
        return tuple(n for n in names if n not in HIDDEN and n not in self.reasons)

    def offered(self, segment_id: str, names: Iterable[str]) -> Tuple[str, ...]:
        """What the transition sector may name on a segment. A pinned effect that broke stays: it shows as Safe Light."""
        pinned = self._pinned.get(segment_id, ())
        return tuple(n for n in names
                     if n not in HIDDEN and (self._offer_all or n not in self.reasons or n in pinned))

    def offer_all(self) -> None:
        """Last resort, when the draw cannot work without the broken effects: they show as Safe Light."""
        self._offer_all = True

    def forget_pins(self) -> None:
        self._pinned = {}

    def fit_layers(self, layers: Tuple[LayerSpec, ...]) -> Tuple[LayerSpec, ...]:
        """Take the broken effects out of the AUTO lists. A list left empty keeps one, shown as Safe Light."""
        if not self.reasons:
            return layers
        fitted = []
        for layer in layers:
            effect, allowed = layer.effect, self.healthy(layer.allowed)
            if layer.allowed and not allowed:
                effect = layer.allowed[0]
            if effect in self.reasons:
                for sid in layer.segments:
                    self._pinned[sid] = self._pinned.get(sid, ()) + (effect,)
            fitted.append(LayerSpec(layer.segments, effect, allowed))
        return tuple(fitted)


class SafeLight(Mode):
    """Steady light in the mood's first colour. Never registered in config/modes.json, never drawn at random."""

    def __init__(self, *args: Any) -> None:
        super().__init__(SAFE_LIGHT, *args)
        self._level = np.zeros((self.nb_of_leds, 3), dtype=np.float64)
        self._step = np.zeros((self.nb_of_leds, 3), dtype=np.float64)
        self._goal = np.zeros(3, dtype=np.float64)

    def start(self) -> None:
        super().start()
        np.multiply(self.mood_colors[0], SAFE_LEVEL, out=self._goal)
        self._level[:] = self._goal

    def take_over(self, picture: np.ndarray) -> None:
        """Glide from this picture instead of jumping."""
        self._level[:] = picture

    def run(self) -> None:
        np.multiply(self.mood_colors[0], SAFE_LEVEL, out=self._goal)
        np.subtract(self._goal, self._level, out=self._step)
        np.multiply(self._step, SAFE_GLIDE, out=self._step)
        np.add(self._level, self._step, out=self._level)
        np.copyto(self.rgb_list, self._level, casting="unsafe")


class Off(Mode):
    """No light."""

    def __init__(self, *args: Any) -> None:
        super().__init__(OFF, *args)

    def run(self) -> None:
        self.rgb_list.fill(0)


class GuardedDrawing:
    """
    Every call from a segment into one of its effects goes through here.

    Expects the attributes of core/Segment.py: modes, activ_mode, target_mode_name, rgb_list...
    """

    def _init_guard(self, broken: Optional[BrokenEffects]) -> None:
        self.broken = broken if broken is not None else BrokenEffects()
        self._last_good = np.zeros((self.nb_of_leds, 3), dtype=np.int32)
        self._safe_light = SafeLight(self.name, self.listener, self.leds, self.indexes, self.rgb_list, self.infos)
        self._next_log = 0.0

    def _ask(self, mode: Any, method: str, *args: Any) -> Any:
        """Call one of the effect's own methods, when it has it. Returns None if the effect broke."""
        call = getattr(mode, method, None)
        if call is None:
            return None
        self.broken.running.set(getattr(mode, "name", ""))
        try:
            return call(*args)
        except Exception as exc:
            self._replace(mode, _describe(exc))
            return None
        finally:
            self.broken.running.set("")

    def _draw(self, mode: Any, buffer: np.ndarray) -> None:
        """Draw one frame of the effect into `buffer`, or of the Safe Light if the effect breaks."""
        mode.rgb_list = buffer
        fault = None
        self.broken.running.set(getattr(mode, "name", ""))
        try:
            with np.errstate(invalid="raise"):  # an integer list cannot hold NaN: catch it on its way in
                mode.update()
            if mode.rgb_list is not buffer:
                fault = f"Drew on its own list, of size {np.shape(mode.rgb_list)} instead of {buffer.shape}"
            elif buffer.size and (buffer.min() < 0 or buffer.max() > 255):
                fault = f"Drew values from {buffer.min()} to {buffer.max()}, outside 0 to 255"
        except Exception as exc:
            fault = _describe(exc)
        self.broken.running.set("")
        mode.rgb_list = self.rgb_list
        if fault is not None:
            self._replace(mode, fault)
            self._safe_light.render(buffer)

    def _use_safe_light(self) -> str:
        self.modes[SAFE_LIGHT] = self._safe_light
        return SAFE_LIGHT

    def _playable(self, name: str) -> str:
        """The effect to really play when `name` is asked for."""
        return self._use_safe_light() if name in self.broken else name

    def _replace(self, mode: Any, reason: str) -> None:
        """Leave the effect out, and put the Safe Light wherever this segment was playing it."""
        name = next((n for n, m in self.modes.items() if m is mode), getattr(mode, "name", "?"))
        self.broken.add(name, self.name, reason)
        mode.isActiv = False
        if name not in (self.activ_mode, self.target_mode_name):
            return
        if SAFE_LIGHT not in (self.activ_mode, self.target_mode_name):
            self._use_safe_light()
            self._safe_light.start()
            self._safe_light.take_over(self._last_good)
        if self.activ_mode == name:
            self.activ_mode = SAFE_LIGHT
        if self.target_mode_name == name:
            self.target_mode_name = SAFE_LIGHT
        if self.activ_mode == self.target_mode_name:  # nothing left to blend
            self._reset_transition_state()

    def _rescue(self, exc: Exception) -> None:
        """Something other than an effect failed while drawing: drop the transition, keep the last good picture."""
        now = time.monotonic()
        if now >= self._next_log:
            self._next_log = now + REPEAT_LOG_S
            logger.error("%s kept its last picture. %s", self.name, _describe(exc), exc_info=exc)
        self._clear_transition()
        self.broken.changed = True  # the transition sector must hear what is really playing
        np.copyto(self.rgb_list, self._last_good)


class StepGuard:
    """`with guard:` around one step of the frame. An error is logged, and the frame goes on without the step."""

    def __init__(self, step: str) -> None:
        self.step = step
        self._next_log = 0.0

    def __enter__(self) -> "StepGuard":
        return self

    def __exit__(self, kind: Any, exc: Any, trace: Any) -> bool:
        if not isinstance(exc, Exception):  # nothing wrong, or the program is being stopped
            return False
        now = time.monotonic()
        if now >= self._next_log:
            self._next_log = now + REPEAT_LOG_S
            logger.error("The show goes on without '%s' this frame. %s", self.step, _describe(exc), exc_info=exc)
        return True
