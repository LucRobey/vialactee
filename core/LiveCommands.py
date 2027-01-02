"""core/LiveCommands.py - What the page By hand of the full app can ask (core/ByHand.py). `applied` is false with a `message`."""
from typing import Any, Dict

import core.ByHand as ByHand
from core.CommandRouter import router


def _answer(problem: str) -> Dict[str, Any]:
    return {"applied": False, "message": problem} if problem else {"applied": True}


@router.register("app", "live_effect")
async def _effect(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """{"effect": name, "strips": [ids]}. A room effect does not need the strips."""
    return _answer(ByHand.put_effect(mm, payload.get("effect"), payload.get("strips")))


@router.register("app", "live_colors")
async def _colors(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """{"colors": the name of a list of the app, the id of one made by a person, or "" for the music}."""
    return _answer(ByHand.put_colors(mm, payload.get("colors")))


@router.register("app", "live_hold")
async def _hold(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    ByHand.take(mm)
    return _answer("")


@router.register("app", "live_back")
async def _back(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    return _answer(ByHand.back(mm))
