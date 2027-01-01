"""
core/MusicCommands.py - What the Music Analyser page asks (app/pages/music.js), on the page "app" of
core/CommandRouter.py: what the engine hears, and which sound it listens to.
"""
import asyncio
from typing import Any, Dict

from core.CommandRouter import router

ANSWER_FIRST_S = 0.5        # the page gets its answer before the engine starts again
NOT_HERE = "The sound input cannot be changed here."


@router.register("app", "music_heard")
async def _handle_music_heard(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """The pictures after `number` of this `run`. Asked at most 10 times a second (AXIOM-04)."""
    heard = mm.music_view.since(payload.get("run"), payload.get("number"))
    return {"applied": True, **heard, "input": mm.sound_input.state() if mm.sound_input else None}


@router.register("app", "choose_sound_input")
async def _handle_choose_sound_input(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    if mm.sound_input is None:
        return {"applied": False, "message": NOT_HERE}
    try:
        restart = await mm.sound_input.choose(payload.get("input"), payload.get("name", ""))
    except ValueError as problem:
        return {"applied": False, "message": str(problem)}
    if restart:
        asyncio.get_running_loop().call_later(ANSWER_FIRST_S, mm._restart_requested.set)
    return {"applied": True, "restart": restart}


@router.register("app", "set_sound_delay")
async def _handle_set_sound_delay(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    if mm.sound_input is None:
        return {"applied": False, "message": NOT_HERE}
    try:
        mm.sound_input.set_delay(payload.get("seconds"))
    except ValueError as problem:
        return {"applied": False, "message": str(problem)}
    return {"applied": True}
