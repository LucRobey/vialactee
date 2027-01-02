"""
transitions/service.py - Default implementation of the front door (TransitionService).

Wires the sector's internals (director clock, manager decisions, engine blending)
directly behind the doors defined in transitions/api.py.
"""
from typing import Any, Dict, Mapping, Optional, Tuple

import numpy as np

from transitions import engine
from transitions.api import (
    InstallationSnapshot,
    LayerSpec,
    MusicSnapshot,
    OrderAck,
    PaletteRequest,
    SceneSource,
    TransitionOrders,
    TransitionService,
    TransitionStatus,
    When,
)
from transitions.director import Transition_Director
from transitions.manager import LocalTransitionManager, TRANSITION_TECHNIQUES

DROP_TECHNIQUE: Dict[str, Any] = {"type": "explosion", "duration": 0.4}

# Automatic (director-fired) triggers that ripple across the installation per segment.
# Full-chandelier musical or manual triggers that must always re-roll every non-blocked segment.
FULL_REROLL_REASONS = frozenset(("request_drop", "drop_impact", "pre_drop_buildup", "song_change"))
# duration is scaled so the climax lands exactly when the drop reaches the speakers, and
# per-segment start offsets would break that alignment. Manual requests (`request_next`,
# `request_drop`) stay instant unless the caller asks for `staggered=True`.
STAGGERED_AUTO_REASONS = frozenset(("timer", "song_change", "structural_change"))

# A new part of the same song changes only this many groups of segments, when the policy can keep the others.
PART_REROLL_GROUPS = 2


class DefaultTransitionService(TransitionService):
    """Synchronous front door of the transition sector."""

    def __init__(self, infos: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(infos)
        service_infos = dict(infos or {})
        if "min_time_between_transitions" not in service_infos:
            service_infos["min_time_between_transitions"] = 5.0
        self._director = Transition_Director(service_infos)
        self._manager = LocalTransitionManager(self._director)
        self._manager.when.enabled = bool(service_infos.get("style_choice", True))
        self._reason = ""
        self._drop_requested = False
        self._last_orders: Dict[str, str] = {}
        self._usual_interval = self._director.configuration_duration

    # --- configuration & allocation ------------------------------------------

    def configure(self, policy_raw: Dict[str, Any]) -> None:
        """Configure the sector policy, delegating to the transition manager."""
        super().configure(policy_raw)
        if hasattr(self._manager, "configure"):
            self._manager.configure(policy_raw)

    def allocate_initial(self, music: Optional[MusicSnapshot] = None) -> Dict[str, str]:
        """Allocate initial modes, delegating to manager or falling back to snapshot."""
        if hasattr(self._manager, "allocate_initial"):
            return self._manager.allocate_initial(music)
        return super().allocate_initial(music)

    def set_layers(self, layers: Tuple[LayerSpec, ...], start: bool = True) -> None:
        self._manager.set_layers(layers)
        self._follow(None)
        self._drop_requested = False
        self._director.is_pending = start
        if start:
            self._reason = "storage_place"
            self._director.reset_cooldown()
            self._manager.schedule_transition(allow_partial=False)

    def set_scene(self, source: Optional[SceneSource], start: bool = True) -> None:
        if source is None:
            self.set_layers((), start=start)
            return
        self.set_layers((), start=False)
        self._follow(source)
        if start:
            self._director.is_pending = True
            self._reason = "scene"
            self._director.reset_cooldown()
            self._manager.schedule_transition(allow_partial=False)

    def _follow(self, source: Optional[SceneSource]) -> None:
        """Who draws the looks from now on, and what the clock listens to."""
        self._manager.scene = source
        self._director.listen_to(drops=source is None or source.on_drop, sections=source is None or source.on_section)
        self._director.set_interval(self._usual_interval if source is None else source.every)

    # --- inputs --------------------------------------------------------------

    def set_installation(self, installation: InstallationSnapshot) -> None:
        super().set_installation(installation)
        self._manager.set_installation(installation.segments, getattr(installation, "modes", ()))
        if installation.room_bounds is not None:
            engine.set_room_bounds(*installation.room_bounds)

    def update(self, dt: float, music: MusicSnapshot) -> Optional[TransitionOrders]:
        self._manager.music = music
        self._manager.when.listen(music)
        director_fired = self._director.update(dt, music)
        if self._drop_requested:
            self._drop_requested = False
            self._reason = "request_drop"
            self._manager.schedule_transition(
                transition_config=dict(DROP_TECHNIQUE),
                quantize_downbeat=False,
                allow_partial=False,
            )
        elif director_fired and self._manager.walk.active and self._director.last_trigger_reason in ("structural_change", "timer"):
            self._director.is_pending = False          # the strips are on their way: a new part or the timer does not stop them
        elif director_fired:
            self._reason = self._director.last_trigger_reason or "timer"
            self._manager.may_walk = self._may_walk(music)
            self._manager.schedule_transition(
                transition_config=self._director.pending_transition_config,
                quantize_downbeat=self._director.pending_quantize_downbeat,
                staggered=self._reason in STAGGERED_AUTO_REASONS,
                max_reroll_groups=PART_REROLL_GROUPS if self._reason == "structural_change" else None,
                allow_partial=self._reason not in FULL_REROLL_REASONS,
            )
            self._manager.may_walk = False
        self._manager.update(dt, music)
        return self._drain()

    def acknowledge(self, ack: OrderAck) -> None:
        for name in ack.accepted:
            target = self._last_orders.get(name)
            if target:
                self._manager.set_active_mode(name, target)
        if not ack.accepted and self._director.is_in_transition:
            self._director.cancel_transition()
        self._last_orders = {}

    # --- requests ------------------------------------------------------------

    def request_next(
        self,
        technique: Optional[str] = None,
        staggered: bool = False,
        stagger_pattern: Optional[Any] = None,
        duration: Optional[float] = None,
        without: str = "",
    ) -> None:
        self._drop_requested = False
        self._reason = "request_next"
        self._director.reset_cooldown()
        self._director.is_pending = True
        self._manager.schedule_transition(
            transition_config=self._resolve(technique, duration),
            quantize_downbeat=True,
            staggered=staggered,
            stagger_pattern=stagger_pattern,
            allow_partial=not without,
            without=without,
        )

    def request_drop(self) -> None:
        self._drop_requested = True
        self._reason = "request_drop"
        self._director.reset_cooldown()
        self._director.is_pending = True
        self._manager._pending_transition = None
        self._manager.walk.cancel()

    def set_locked(self, locked: bool) -> None:
        self._director.locked = bool(locked)
        if locked:
            # HOLD also withdraws anything queued but not yet started (waiting for a
            # downbeat, armed musical triggers), so nothing fires after the switch.
            # A transition already running is left to finish.
            d = self._director
            d.is_pending = False
            d._song_change_armed = False
            d._structural_change_armed = False
            d._drop_buildup_armed = False
            self._drop_requested = False
            self._manager._pending_transition = None
            self._manager.walk.cancel()

    def set_style_choice(self, enabled: bool) -> None:
        self._manager.when.enabled = bool(enabled)

    def set_when(self, effects: Mapping[str, When], transitions: Mapping[str, When]) -> None:
        self._manager.when.effects, self._manager.when.transitions = dict(effects), dict(transitions)

    def settle(self, seconds: float) -> None:
        self._director.settle_remaining = float(seconds)

    def restart_interval(self) -> None:
        self._director.restart_interval()

    def set_auto_interval(self, seconds: float) -> None:
        self._usual_interval = float(seconds)
        if self._manager.scene is None:             # a scene has its own
            self._director.configuration_duration = self._usual_interval

    # --- outputs -------------------------------------------------------------

    def blend(
        self,
        dest_buffer: np.ndarray,
        incoming_buffer: np.ndarray,
        progress: float,
        technique: str,
        coords: Optional[np.ndarray] = None,
    ) -> None:
        engine.apply_transition(dest_buffer, incoming_buffer, progress, technique, coords)

    def get_status(self) -> TransitionStatus:
        d, style = self._director, self._manager.when
        return TransitionStatus(
            state=d.state,
            progress=float(d.transition_progress),
            is_in_transition=d.is_in_transition,
            is_cooling_down=d.is_cooling_down,
            is_locked=d.locked,
            auto_interval=float(d.configuration_duration),
            technique=d.transition_type,
            cooldown_remaining=float(d.cooldown_remaining),
            is_pending=bool(d.is_pending or self._manager._pending_transition is not None or self._manager.walk.active),
            style=style.heard,
            style_state=style.state,
            last_pick_style=self._manager.last_pick[0],
            last_pick=self._manager.last_pick[1],
        )

    # --- internals -----------------------------------------------------------

    def _may_walk(self, music: MusicSnapshot) -> bool:
        """The timer alone may change the room one strip per bar, on a steady groove whose bar is known; a new song, a new
        part or a request must be seen at once."""
        return self._reason == "timer" and music.is_rhythmic and music.bar_position > 0 and not music.is_kick_away

    def _resolve(
        self,
        technique: Optional[str],
        duration: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        if technique in (None, "", "AUTO"):
            if duration is None:
                return None
            cfg = dict(self._manager.roll_auto_transition_technique())
            cfg["duration"] = max(0.1, float(duration))
            return cfg
        if technique in TRANSITION_TECHNIQUES:
            cfg = dict(TRANSITION_TECHNIQUES[technique])
        else:
            cfg = {"type": technique, "duration": 2.0}
        if duration is not None:
            cfg["duration"] = max(0.1, float(duration))
        return cfg

    def _drain(self) -> Optional[TransitionOrders]:
        orders = self._manager.pop_orders()
        if not orders:
            if not self._director.is_pending and self._manager._pending_transition is None and not self._drop_requested:
                self._reason = ""
            return None
        for o in orders:
            self._last_orders[o.segment] = o.target_mode
        reason = self._reason
        self._reason = ""
        palette = PaletteRequest(self._manager.palette) if self._manager.palette else None
        return TransitionOrders(orders=orders, reason=reason, palette=palette)
