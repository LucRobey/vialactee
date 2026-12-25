"""
core/ShowKeeper.py - The show comes back the same after Light Guard started the app again.

Used only with `Main.py --show-memory FOLDER`, which Light Guard adds. The files are described in
light_guard/show_memory.py.

- Saves twice a second, if it changed: the Storage Place, HOLD or LIVE, and the effect of each segment.
- Tells which effect is drawing at each moment, so that Light Guard knows which one was stuck.
- At the start, leaves out the effects that were stuck and puts the saved show back. It then stays for 10 s.
"""
import asyncio
import logging
from pathlib import Path
from typing import Any, Dict

import core.PanelCommands as PanelCommands
from core.EffectGuard import SAFE_LIGHT
from light_guard import show_memory

logger = logging.getLogger("ShowKeeper")

SAVE_EVERY_S = 0.5
SETTLE_S = 10.0             # the music analyzer, just started, takes the first sound for a drop


class ShowKeeper:
    def __init__(self, folder: str, mode_master: Any) -> None:
        self._folder = Path(folder)
        self._file = show_memory.show_file(folder)
        self._mode_master = mode_master
        self._left_out = [name for name in show_memory.left_out(folder) if name != SAFE_LIGHT]
        self.restored = False
        try:
            mode_master.broken_effects.running = show_memory.RunningEffect(folder)
        except OSError as exc:
            logger.warning("(SK) Light Guard cannot be told which effect is running: %s", exc)
        try:
            self._leave_out_stuck_effects()
            self._restore(show_memory.read(self._file))
        except Exception:  # a strange file must not stop the app from starting
            logger.exception("(SK) The show could not be put back. It starts as usual.")

    def _leave_out_stuck_effects(self) -> None:
        mm = self._mode_master
        for name in self._left_out:
            mm.broken_effects.add(name, "the whole show", "It was stuck, and Light Guard started the app again.")
        if any(segment.activ_mode in mm.broken_effects for segment in mm.segments_list):
            mm.initiate_modes()  # draws again, without them

    def _restore(self, show: Dict[str, Any]) -> None:
        effects = show.get("effects")
        if not isinstance(effects, dict):
            return
        mm = self._mode_master
        all_back = True
        for segment in mm.segments_list:
            effect = effects.get(segment.id)
            if effect in segment.modes and effect not in mm.broken_effects:
                segment.force_mode(effect)
            else:
                all_back = False
        place = show.get("place")
        if place:
            # If an effect is missing, the place draws another one.
            problem = PanelCommands.start_storage_place(mm, place, start=not all_back)
            if problem:
                logger.warning("(SK) The Storage Place did not come back: %s", problem)
        else:  # a room effect that was picked by hand
            mm.handle_panel_command({"type": "set_mode_scope", "scope": "global", "mode": show.get("room_effect")})
        mm.transitions.set_locked(show.get("locked") is True)
        mm.transitions.settle(SETTLE_S)
        self.restored = True
        logger.info("(SK) The show is back: %s", place or show.get("room_effect"))

    def _show(self) -> Dict[str, Any]:
        mm = self._mode_master
        effects = {segment.id: segment.activ_mode for segment in mm.segments_list
                   if segment.activ_mode != SAFE_LIGHT}
        place = mm._storage_place
        return {
            "place": place,
            "room_effect": "" if place else next(iter(effects.values()), ""),
            "locked": bool(mm.transitions.get_status().is_locked),
            "effects": effects,
            "left_out": self._left_out,
        }

    async def save_forever(self) -> None:
        saved = None
        loop = asyncio.get_running_loop()
        while True:
            show = self._show()
            if show != saved and await loop.run_in_executor(None, show_memory.write, self._file, show):
                saved = show
            await asyncio.sleep(SAVE_EVERY_S)
