"""
core/AppCommands.py - What the full app (folder `app`) can ask, beyond the actions it shares with the
older pages. Each action is registered on the page "app" of core/CommandRouter.py and reached through
connectors/App_Door.py. A new page of the app adds its own file next to this one.
"""
from typing import Any, Dict

from core.CommandRouter import router


@router.register("app", "new_look")
async def _handle_new_look(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Draw other effects, from the next beat."""
    if mm.transitions.get_status().is_locked:
        return {"applied": False, "reason": "locked", "message": "The look is on HOLD."}
    problem = mm.decks.new_look(mm.decks.live)
    return {"applied": False, "message": problem} if problem else {"applied": True}
