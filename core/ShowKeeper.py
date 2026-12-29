"""
core/ShowKeeper.py - The show comes back the same after Light Guard started the app again.

Used only with `Main.py --show-memory FOLDER`, which Light Guard adds. The files are described in
light_guard/show_memory.py.

- Saves twice a second, if it changed: the scene and the effects of each deck, HOLD or LIVE, and the cue.
- Tells which effect is drawing at each moment, so that Light Guard knows which one was stuck.
- At the start, leaves out the effects that were stuck and puts the saved show back. It then stays for 10 s.
- After a night, or when another chandelier was opened, only the scene comes back: each chandelier keeps the id of
  its last one in "scenes". The effects of one chandelier are never put on another one.
"""
import asyncio
import logging
from pathlib import Path
from typing import Any, Dict

import core.ByHand as ByHand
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
        self._scenes: Dict[str, str] = {}       # the last scene of each chandelier, by its id
        self.restored = False
        try:
            mode_master.broken_effects.tell_running(show_memory.RunningEffect(folder))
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
        if any(segment.activ_mode in mm.broken_effects for deck in mm.decks for segment in deck.segments_list):
            mm.initiate_modes()  # draws again, without them

    def _restore(self, show: Dict[str, Any]) -> None:
        mm, effects, scenes = self._mode_master, show.get("effects"), show.get("scenes")
        if isinstance(scenes, dict):
            self._scenes = {chandelier: scene for chandelier, scene in scenes.items() if isinstance(scene, str)}
        if not isinstance(effects, dict) or show.get("chandelier", mm.hardware_profile) != mm.hardware_profile:
            self._start_the_scene(show.get("place"))
            return
        if show.get("deck") in ("A", "B"):
            mm.decks.start_on(show["deck"])
        all_back = self._put_effects_back(mm, effects)
        place, held = show.get("place"), show.get("by_hand")
        if isinstance(held, dict):
            before = mm._storage_places.find(held.get("scene"))
            if before is not None:      # its settings, and the way back
                PanelCommands.start_storage_place(mm, before.name, start=False)
            ByHand.put_back(mm, held)
        elif place:
            # If an effect is missing, the place draws another one.
            problem = PanelCommands.start_storage_place(mm, place, start=not all_back)
            if problem:
                logger.warning("(SK) The Storage Place did not come back: %s", problem)
        else:  # a room effect that was picked by hand
            mm.handle_panel_command({"type": "set_mode_scope", "scope": "global", "mode": show.get("room_effect")})
        mm.transitions.set_locked(show.get("locked") is True)
        mm.transitions.settle(SETTLE_S)
        other = show.get("other_deck")
        if isinstance(other, dict) and isinstance(other.get("effects"), dict) and other.get("place"):
            hidden = mm.decks.hidden
            if self._put_effects_back(hidden, other["effects"]):
                PanelCommands.start_storage_place(hidden, other["place"], start=False)
            else:
                hidden.load(other["place"])
        mm.cues.put_back(show.get("cues"))
        self.restored = True
        logger.info("(SK) The show is back: %s", place or show.get("room_effect"))

    def _start_the_scene(self, same_name: Any) -> None:
        """The last scene of this chandelier, with new effects. If it had none, the one of the same name."""
        mm = self._mode_master
        scene = mm._storage_places.find(self._scenes.get(mm.hardware_profile))
        name = scene.name if scene is not None else same_name
        if isinstance(name, str) and name and not PanelCommands.start_storage_place(mm, name):
            mm.transitions.settle(SETTLE_S)
            self.restored = True

    def _last_scene(self) -> str:
        mm = self._mode_master
        held = mm.decks.live.by_hand
        return held["scene"] if held else mm._storage_places.id_of(mm._storage_place)

    @staticmethod
    def _put_effects_back(deck: Any, effects: Dict[str, Any]) -> bool:
        """True when every strip has its effect again."""
        all_back = True
        for segment in deck.segments_list:
            effect = effects.get(segment.id)
            if effect in segment.modes and effect not in deck.broken_effects:
                segment.force_mode(effect)
            else:
                all_back = False
        return all_back

    @staticmethod
    def _effects(deck: Any) -> Dict[str, str]:
        return {segment.id: segment.activ_mode for segment in deck.segments_list if segment.activ_mode != SAFE_LIGHT}

    def _show(self) -> Dict[str, Any]:
        mm = self._mode_master
        effects = self._effects(mm)
        place = mm._storage_place
        if scene := self._last_scene():
            self._scenes[mm.hardware_profile] = scene
        return {
            "chandelier": mm.hardware_profile,
            "scenes": dict(self._scenes),
            "place": place,
            "by_hand": dict(mm.decks.live.by_hand) if mm.decks.live.by_hand else None,
            "room_effect": "" if place else next(iter(effects.values()), ""),
            "locked": bool(mm.transitions.get_status().is_locked),
            "effects": effects,
            "left_out": self._left_out,
            "deck": mm.decks.live.name,
            "other_deck": {"place": mm.decks.hidden._storage_place, "effects": self._effects(mm.decks.hidden)},
            "cues": mm.cues.memory(),
        }

    async def save_forever(self) -> None:
        saved = None
        loop = asyncio.get_running_loop()
        while True:
            show = self._show()
            if show != saved and await loop.run_in_executor(None, show_memory.write, self._file, show):
                saved = show
            await asyncio.sleep(SAVE_EVERY_S)
