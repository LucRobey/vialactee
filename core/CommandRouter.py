"""
CommandRouter: Decorator-based instruction routing extracted from Mode_master.

Replaces the 199-line if/else cascade in Mode_master.process_instruction with
a clean registration API. Each handler is a standalone async function registered
by (page, action) pair.
"""
import logging
from typing import Dict, Any, Callable, Awaitable, Optional, Tuple

import core.PanelCommands as PanelCommands
from modes.Mode import Mode
from mood.api import DEFAULT_MANUAL_HOLD

logger = logging.getLogger(__name__)

# Type alias for handler functions
InstructionHandler = Callable[..., Awaitable[Dict[str, Any]]]


class CommandRouter:
    """
    Routes WebSocket instructions to registered handler functions.

    Usage:
        router = CommandRouter()

        @router.register("live_deck", "set_luminosity")
        async def handle_set_luminosity(mode_master, payload):
            ...
            return {"applied": True}

        result = await router.dispatch(mode_master, instruction)
    """

    def __init__(self) -> None:
        self._handlers: Dict[Tuple[str, str], InstructionHandler] = {}

    def register(self, page: str, action: str) -> Callable:
        """Decorator to register a handler for a (page, action) pair."""
        def decorator(func: InstructionHandler) -> InstructionHandler:
            key = (page, action)
            if key in self._handlers:
                logger.warning(f"(CR) Overwriting handler for {page}/{action}")
            self._handlers[key] = func
            return func
        return decorator

    async def dispatch(self, mode_master: Any, instruction: Dict[str, Any]) -> Dict[str, Any]:
        """
        Dispatch an instruction to the appropriate registered handler.

        Args:
            mode_master: The Mode_master instance (passed as context to handlers).
            instruction: The instruction dict with 'page', 'action', 'payload' keys.

        Returns:
            A result dict with at minimum {"applied": True/False}.
        """
        page = instruction.get("page")
        action = instruction.get("action")
        payload = instruction.get("payload", {})

        if not isinstance(payload, dict):
            return {"applied": False, "reason": "invalid_payload"}

        handler = self._handlers.get((page, action))
        if handler is None:
            return {"applied": False, "reason": "unsupported_instruction"}

        try:
            return await handler(mode_master, payload)
        except Exception as e:
            logger.error(f"(CR) Handler error for {page}/{action}: {e}")
            return {"applied": False, "reason": "handler_error", "message": str(e)}


# ============================================================
# GLOBAL ROUTER INSTANCE — handlers registered below
# ============================================================
router = CommandRouter()


# ========================
# PAGE: live_deck
# ========================

@router.register("live_deck", "set_luminosity")
async def _handle_set_luminosity(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    value = payload.get("value")
    if isinstance(value, (int, float)):
        persisted_value = int(round(max(0.0, min(100.0, float(value)))))
        mm.listener.luminosite = persisted_value / 100.0
        mm._persist_app_config_value("luminosity", persisted_value)
        return {"applied": True}
    return {"applied": False, "reason": "invalid_value"}


@router.register("live_deck", "set_sensibility")
async def _handle_set_sensibility(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    value = payload.get("value")
    if isinstance(value, (int, float)):
        persisted_value = int(round(max(0.0, min(100.0, float(value)))))
        mm.listener.sensi = persisted_value / 100.0
        mm._persist_app_config_value("sensibility", persisted_value)
        return {"applied": True}
    return {"applied": False, "reason": "invalid_value"}


@router.register("live_deck", "set_auto_transition_time")
async def _handle_set_auto_transition_time(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    value = payload.get("value")
    if isinstance(value, (int, float)):
        persisted_value = int(round(max(1.0, float(value))))
        for deck in mm.decks:
            deck.transitions.set_auto_interval(persisted_value)
        mm._persist_app_config_value("auto_transition_time", persisted_value)
        return {"applied": True}
    return {"applied": False, "reason": "invalid_value"}


@router.register("live_deck", "select_transition")
async def _handle_select_transition(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    return {"applied": False, "reason": "transition_selection_retired"}


@router.register("live_deck", "select_mood")
async def _handle_select_mood(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    palette = payload.get("palette") or payload.get("mood")
    if not isinstance(palette, str):
        return {"applied": False, "reason": "invalid_palette"}
    success = mm.mood.request_palette(palette, hold=DEFAULT_MANUAL_HOLD)
    if success:
        return {"applied": True, "mood": palette}
    return {"applied": False, "reason": "unknown_palette"}


@router.register("live_deck", "go_to_next_configuration")
async def _handle_go_to_next_configuration(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    mm.transitions.request_next()
    return {"applied": True}


@router.register("live_deck", "manual_drop")
async def _handle_manual_drop(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    mm.transitions.request_drop()
    return {"applied": True}


@router.register("live_deck", "lock_current_configuration")
async def _handle_lock_current_configuration(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    locked = payload.get("locked")
    mm.transitions.set_locked(bool(locked))
    return {"applied": True}


@router.register("live_deck", "set_style_choice")
async def _handle_set_style_choice(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    applied = PanelCommands.set_style_choice(mm, payload)
    return {"applied": True} if applied else {"applied": False, "reason": "invalid_value"}


@router.register("live_deck", "start_storage_place")
async def _handle_start_storage_place(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    reason = mm.cues.play_by_hand(payload.get("name"))      # fades in with the free deck
    if reason:
        return {"applied": False, "reason": "storage_place_refused", "message": reason}
    return {"applied": True}


@router.register("live_deck", "tap_beat")
async def _handle_tap_beat(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    at = payload.get("at")          # when it was pressed (time.time()), if the page knows
    result = mm.listener.tap_beat(at if isinstance(at, (int, float)) else None)
    if result is None:
        return {"applied": False, "reason": "sound_not_live"}
    return {"applied": True, **result}


@router.register("live_deck", "auto_beat")
async def _handle_auto_beat(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    return {"applied": True} if mm.listener.auto_beat() else {"applied": False, "reason": "sound_not_live"}


# ========================
# PAGE: topology
# ========================

@router.register("topology", "select_segment_mode")
async def _handle_topology_select_segment_mode(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    segment_name = mm._segment_name_from_id(payload.get("segmentId"))
    mode_name = payload.get("mode")
    if segment_name is None or not isinstance(mode_name, str):
        return {"applied": False, "reason": "invalid_segment_or_mode"}
    segment = mm._find_segment_by_name(segment_name)
    if segment is None:
        return {"applied": False, "reason": "unknown_segment"}
    # Same path as the desktop panel: swaps the segment (or all of them for a Global Mode) and
    # switches the transition sector between global and per-segment scope to match.
    broken_name = segment._normalize_mode_name(mode_name)
    if broken_name in mm.broken_effects:
        return {"applied": False, "reason": "broken_effect",
                "message": f"{broken_name} broke and is left out until the app restarts"}
    if not PanelCommands.select_segment_mode(mm, segment_name, mode_name):
        return {"applied": False, "reason": "unknown_mode"}
    return {"applied": True}


@router.register("topology", "toggle_segment_direction")
async def _handle_topology_toggle_segment_direction(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    segment_name = mm._segment_name_from_id(payload.get("segmentId"))
    direction = payload.get("direction")
    if segment_name is None or direction not in ("UP", "DOWN"):
        return {"applied": False, "reason": "invalid_segment_or_direction"}
    segment = mm._find_segment_by_name(segment_name)
    if segment is None:
        return {"applied": False, "reason": "unknown_segment"}
    segment.change_way(direction)
    return {"applied": True}


# ========================
# PAGE: mode_settings
# ========================

@router.register("mode_settings", "set_mode_setting")
async def _handle_set_mode_setting(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    mode_name = payload.get("mode")
    setting_key = payload.get("key")
    if not isinstance(mode_name, str) or not isinstance(setting_key, str):
        return {"applied": False, "reason": "invalid_mode_setting"}

    descriptor = mm._get_mode_setting_descriptor(mode_name, setting_key)
    if descriptor is None:
        return {"applied": False, "reason": "unknown_mode_setting"}

    normalized_value, ok = Mode.normalize_setting_value(descriptor, payload.get("value"))
    if not ok:
        return {"applied": False, "reason": "invalid_setting_value"}

    current_mode_settings = mm._copy_mode_settings_map(mm.mode_settings)
    current_mode_settings.setdefault(mode_name, {})
    current_mode_settings[mode_name][setting_key] = normalized_value
    mm.mode_settings = current_mode_settings

    mm._apply_active_mode_settings()
    persisted = mm._persist_mode_settings()

    return {
        "applied": True,
        "mode": mode_name,
        "key": setting_key,
        "value": normalized_value,
        "persisted": persisted,
    }


# ========================
# PAGE: system
# ========================

@router.register("system", "restart_python_loop")
async def _handle_restart_python_loop(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    import asyncio
    if mm.pending_system_action is not None:
        return {"applied": False, "reason": "system_action_already_pending"}

    capability = mm.system_status.get_restart_python_capability()
    if not capability.get("available", False):
        message = capability.get("reason") or "Python restart is unavailable."
        mm._set_system_action_feedback("restart_python_loop", "error", message)
        return {"applied": False, "reason": "restart_python_unavailable", "message": message}

    mm.pending_system_action = "restart_python_loop"
    mm._set_system_action_feedback(
        "restart_python_loop",
        "pending",
        "Restarting the Python process...",
    )
    asyncio.create_task(mm._restart_python_process_task())
    return {"applied": True, "status": "pending"}


@router.register("system", "restart_raspberry_pi")
async def _handle_restart_raspberry_pi(mm: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    import asyncio
    if mm.pending_system_action is not None:
        return {"applied": False, "reason": "system_action_already_pending"}

    capability = mm.system_status.get_reboot_raspberry_capability()
    if not capability.get("available", False):
        message = capability.get("reason") or "Raspberry reboot is unavailable."
        mm._set_system_action_feedback("restart_raspberry_pi", "error", message)
        return {"applied": False, "reason": "restart_raspberry_unavailable", "message": message}

    mm.pending_system_action = "restart_raspberry_pi"
    mm._set_system_action_feedback(
        "restart_raspberry_pi",
        "pending",
        "Reboot command queued. The app should return automatically after boot.",
    )
    asyncio.create_task(mm._reboot_raspberry_task())
    return {"applied": True, "status": "pending"}
