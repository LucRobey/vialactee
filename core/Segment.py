from typing import Dict, Any, List, Optional
import config.Configuration_manager as Configuration_manager
import core.EffectGuard as EffectGuard

import numpy as np
import logging
import importlib
import json
import os

class Segment(EffectGuard.GuardedDrawing):
    """
    Represents a physical LED segment in the installation.
    
    A segment manages its own local buffer, active mode, and transition state.
    It acts as the intermediary between the visual modes and the actual hardware 
    LED array.
    """
    
    listener = None

    # Parsed config/modes.json shared by every segment: {(abs_path, mtime_ns): parsed_json}
    _MODES_CONFIG_CACHE: Dict[Any, Dict[str, Any]] = {}

    def __init__(self, name: str, listener: Any, leds: Any, indexes: List[int], orientation: str, infos: Dict[str, Any], seg_id: str = "", tags: Any = (), broken: Optional[EffectGuard.BrokenEffects] = None) -> None:
        """
        Initialize a new Segment.

        Args:
            name (str): The unique identifier name of the segment (e.g., 'Segment v4').
            listener: Reference to the global audio listener for reactivity.
            leds: Shared list/array of the global LED strip.
            indexes (list): The specific hardware indices belonging to this segment.
            orientation (str): 'horizontal' or 'vertical' layout orientation.
            infos: Additional configuration metadata.
            broken: Effects left out of the show, shared by all the segments.
        """
        self.name = name
        self.id = str(seg_id or (name[8:].strip() if name.startswith("Segment ") else name))
        self.tags = tuple(dict.fromkeys([*(tags or ()), f"orientation:{orientation}"]))
        self.logger = logging.getLogger(f"Segment.{self.name}")
        self.leds = leds
        self.indexes = indexes
        self.orientation = orientation
        self.infos = infos
        self._configuration_manager = Configuration_manager.Configurations_manager(infos)
        self.nb_of_leds=len(self.indexes)
        if self.listener is None:
            self.listener = listener
        self.rgb_list = np.zeros((len(indexes), 3), dtype=np.int32)
        self.dual_rgb_list = np.zeros((len(indexes), 3), dtype=np.int32)
        self._scaled_buffer = np.zeros((len(indexes), 3), dtype=np.int32)
        self._reversed_indexes = list(reversed(indexes))
        
        self.coords_array = None
        self._reversed_coords_array = None
        self._load_coordinates()
        
        self.isBlocked = False

        self.way = "UP"
        self.activ_mode = "Shining Stars"

        self.is_in_transition = False
        self.target_mode_name = None
        self.transition_technique: Optional[str] = None
        self.transition_duration: float = 2.0
        self.transition_start_offset: float = 0.0
        self.transition_elapsed: float = 0.0
        self.transition_mode_handshake: bool = True

        self.modes = {}
        self.calm: Any = None   # its CalmLayer, given by Mode_master
        self._init_guard(broken)
        self.initiate_modes(orientation)

    def _load_coordinates(self) -> None:
        """
        Load the 2D spatial coordinates for this segment's LEDs from the configuration.
        
        This is used for physics-based spatial transitions (e.g., gravity drops).
        """
        coords_list = self._configuration_manager.get_segment_coordinates(self.name)
        if coords_list is None:
            self.logger.warning(f"Could not find coordinates for {self.name} in segments configuration")
        elif len(coords_list) < self.nb_of_leds:
            self.logger.warning(f"Coordinate length mismatch for {self.name}. Expected {self.nb_of_leds}, got {len(coords_list)}")
        else:
            self.coords_array = np.array(coords_list[:self.nb_of_leds])
            self._reversed_coords_array = self.coords_array[::-1]


    def _complete_transition(self, activ_mode_obj: Any) -> None:
        """Hand the segment over to the target mode once its transition has finished."""
        np.copyto(self.rgb_list, self.dual_rgb_list)
        self.activ_mode = self.target_mode_name
        self._reset_transition_state()
        self._ask(activ_mode_obj, "on_transition_reset")
        self._ask(activ_mode_obj, "terminate")
        self._ask(self.modes.get(self.activ_mode), "on_transition_reset")
        new_activ_obj = self.modes.get(self.activ_mode)
        if new_activ_obj is not None and new_activ_obj.isActiv:
            self._draw(new_activ_obj, self.rgb_list)
        self.update_leds()
        if hasattr(self.leds, "set_segment_mode"):
            self.leds.set_segment_mode(self.name, self.activ_mode, None)

    def _reset_transition_state(self) -> None:
        self.is_in_transition = False
        self.target_mode_name = None
        self.transition_technique = None
        self.transition_elapsed = 0.0
        self.transition_mode_handshake = True

    def update(self, status: Any, blend: Any, dt: Optional[float] = None) -> None:
        """Draw one frame. Whatever fails here stays inside this segment (core/EffectGuard.py)."""
        try:
            self._update_frame(status, blend, dt)
        except Exception as exc:
            self._rescue(exc)

    def _update_frame(self, status: Any, blend: Any, dt: Optional[float]) -> None:
        """
        Update the current active mode and handle any ongoing visual transitions.
        
        This method executes the active visual mode, processes dual-buffer mixing 
        if a transition is in progress, and finally flushes the local buffer to 
        the global hardware LED array.
        """
        if not self.is_in_transition:
            if self.modes[self.activ_mode].isActiv:
                self._draw(self.modes[self.activ_mode], self.rgb_list)
            else:
                self.logger.warning("(S) erreur, on update un mode qui n'a pas été start ")
        else:
            # State machine for transitions
            target_mode = self.modes.get(self.target_mode_name)
            activ_mode_obj = self.modes.get(self.activ_mode)
            status_state = getattr(status, "state", None)

            if dt is not None:
                self.transition_elapsed += dt
                dur = self.transition_duration if self.transition_duration > 0.0 else 1e-6
                offset = self.transition_start_offset

                if self.transition_elapsed < offset:
                    # Before start_offset: remain entirely in active mode
                    if activ_mode_obj is not None and activ_mode_obj.isActiv:
                        self._draw(activ_mode_obj, self.rgb_list)
                    self.update_leds()
                    if hasattr(self.leds, "set_segment_mode"):
                        self.leds.set_segment_mode(self.name, self.activ_mode, self.target_mode_name)
                    return
                elif self.transition_elapsed >= offset + dur:
                    self._complete_transition(activ_mode_obj)
                    return
                else:
                    prog = (self.transition_elapsed - offset) / dur
                    prog = 1.0 if prog > 1.0 else (0.0 if prog < 0.0 else prog)
            else:
                # dt is None: backwards compatibility mode
                prog = float(getattr(status, "progress", 0.0))
                if status_state == "PASSATION" or prog >= 1.0:
                    self._complete_transition(activ_mode_obj)
                    return

            # Segment is rendering dual buffer transition
            if self.transition_mode_handshake:
                self._ask(activ_mode_obj, "on_transition_exit", prog)
                self._ask(target_mode, "on_transition_enter", prog)
                activ_mode_obj = self.modes.get(self.activ_mode)

            if activ_mode_obj is not None and activ_mode_obj.isActiv:
                self._draw(activ_mode_obj, self.rgb_list)
            else:
                self.logger.warning("(S) erreur, on update un mode qui n'a pas été start ")

            # --- UPDATE NEW MODE INTO SECONDARY BUFFER ---
            target_mode = self.modes.get(self.target_mode_name)
            if target_mode is not None and target_mode.isActiv:
                self._draw(target_mode, self.dual_rgb_list)

            if activ_mode_obj is not None and self.is_in_transition:
                # --- SPATIAL MIX BOTH BUFFERS INTO PRIMARY BUFFER ---
                active_coords = self._reversed_coords_array if (self.way == "DOWN" and self._reversed_coords_array is not None) else self.coords_array
                tech = self.transition_technique or getattr(status, "technique", None) or "fade_in_out"
                blend(self.rgb_list, self.dual_rgb_list, prog, tech, active_coords)
        
        self.update_leds()

        # Forward mode info to hardware-side visualizers (only Fake_leds reacts;
        # real hardware does not implement this method and is bypassed).
        if hasattr(self.leds, "set_segment_mode"):
            target = self.target_mode_name if self.is_in_transition else None
            self.leds.set_segment_mode(self.name, self.activ_mode, target)
        
    #Load the json modes.json and initiate the modes 
    def _load_modes_config(self) -> Optional[Dict[str, Any]]:
        """
        Return the parsed config/modes.json, reading the file only when it has not been
        read yet (or has changed on disk). Shared by all segments of the process.
        """
        config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'modes.json')
        try:
            key = (os.path.abspath(config_path), os.stat(config_path).st_mtime_ns)
            cached = Segment._MODES_CONFIG_CACHE.get(key)
            if cached is None:
                with open(config_path, 'r') as f:
                    cached = json.load(f)
                Segment._MODES_CONFIG_CACHE.clear()  # keep only the latest version
                Segment._MODES_CONFIG_CACHE[key] = cached
            return cached
        except Exception as e:
            self.logger.error(f"Failed to load modes.json: {e}")
            return None

    def initiate_modes(self, orientation: str) -> None:
        """
        Dynamically load and instantiate all available visual modes for this segment
        based on the modes.json configuration file.

        Args:
            orientation (str): Segment orientation ('vertical' or 'horizontal').
        """
        self.modes = {}
        
        mode_config = self._load_modes_config()
        if mode_config is None:
            return
            
        args = (self.name, self.listener, self.leds, self.indexes, self.rgb_list, self.infos)
        
        def load_mode_list(mode_list):
            for mode_info in mode_list:
                try:
                    mode_name = mode_info["name"]
                    module_name = f"modes.{mode_info['module']}"
                    class_name = mode_info["class"]
                    
                    module = importlib.import_module(module_name)
                    mode_class = getattr(module, class_name)
                    
                    instance = mode_class(mode_name, *args)
                    # Global Modes need the real segment geometry, which is only known after construction.
                    if hasattr(instance, "bind_segment_geometry"):
                        instance.bind_segment_geometry(self.id, self.orientation, self.tags, self.coords_array)
                    self.modes[mode_name] = instance
                except Exception as e:
                    self.logger.error(f"Failed to load mode {mode_info.get('name', 'Unknown')}: {e}")

        # Load standard modes
        load_mode_list(mode_config.get("standard_modes", []) + mode_config.get("global_modes", []))

        if orientation == "vertical":
            load_mode_list(mode_config.get("vertical_modes", []))
            
        self.modes[EffectGuard.OFF] = EffectGuard.Off(*args)

        # Ensure the default mode is started upon initialization, or whatever could be loaded
        if self.activ_mode not in self.modes:
            self.activ_mode = next((n for n in self.modes if n != EffectGuard.OFF), None) or self._use_safe_light()
        self._ask(self.modes[self.activ_mode], "start")
        
    def update_leds(self) -> None:
        """Flush the local segment RGB buffer to the global LED array without allocation."""
        np.clip(self.rgb_list, 0, 255, out=self._last_good)  # the LEDs keep one byte per colour: 300 would show as 44
        forward = self.way == "UP" or getattr(self.modes.get(self.activ_mode), "IS_GLOBAL", False)
        picture = self._last_good
        if self.calm is not None:
            shown = self.target_mode_name if self.is_in_transition else self.activ_mode
            self.calm.follow(off=shown == EffectGuard.OFF)
            if self.calm.showing:
                picture = self.calm.mix(picture, reverse=not forward)   # no music: core/CalmLook.py
        np.multiply(picture, self.listener.luminosite, out=self._scaled_buffer, casting='unsafe')
        if forward:
            self.leds[self.indexes] = self._scaled_buffer
        else:
            self.leds[self._reversed_indexes] = self._scaled_buffer

    def change_way(self, new_way: str) -> None:
        """Change the propagation direction ('UP' or 'DOWN') of visual effects on the segment."""
        self.logger.debug(f"le {self.name} change de sens {self.way} pour {new_way}")
        self.way = new_way

    def switch_way(self) -> None:
        """Toggle the current propagation direction between 'UP' and 'DOWN'."""
        new_way = "DOWN" if self.way == "UP" else "UP"
        self.logger.debug("switch")
        self.change_way(new_way)

    def _clear_transition(self, reset_timing: bool = False) -> None:
        """
        Abandon any pending transition: terminate the incoming mode (if one was being
        prepared) and reset the transition state. With reset_timing, duration/offset also
        go back to their defaults.
        """
        if self.is_in_transition and self.target_mode_name and self.target_mode_name in self.modes:
            target_obj = self.modes[self.target_mode_name]
            self._ask(target_obj, "on_transition_reset")
            self._ask(target_obj, "terminate")
        self._ask(self.modes.get(self.activ_mode), "on_transition_reset")
        self._reset_transition_state()
        if reset_timing:
            self.transition_duration = 2.0
            self.transition_start_offset = 0.0

    def _swap_active_mode(self, mode_name: str) -> None:
        """Terminate the current mode and start `mode_name` as the active one."""
        previous, self.activ_mode = self.modes[self.activ_mode], mode_name
        self._ask(previous, "terminate")
        self._ask(self.modes[self.activ_mode], "start")

    def execute_mode_swap(self, mode_name: str) -> None:
        """
        Instantly swap to a new visual mode without any transition effects.

        Args:
            mode_name (str): The name of the target mode to switch to.
        """
        mode_name = self._normalize_mode_name(mode_name)
        if mode_name not in self.modes:
            self.logger.warning(f"ALERTE CE MODE :{mode_name} n'existe pas pour {self.name}")
            return

        self._clear_transition(reset_timing=True)
        self._swap_active_mode(self._playable(mode_name))
        self.logger.info(f"{self.name} a changé de mode pour {mode_name}")

    def change_mode(self, mode_name: str, transition_config: Optional[Dict[str, Any]] = None) -> None:
        """
        Request a mode change, optionally using a dual-buffer transition effect.

        Args:
            mode_name (str): The name of the target mode.
            transition_config (dict, optional): Configuration defining the type and 
                duration of the transition. Defaults to None (instant swap).
        """
        if not self.isBlocked:
            target_name = self._normalize_mode_name(mode_name)
            if target_name not in self.modes:
                self.logger.warning(f"ALERTE CE MODE :{target_name} n'existe pas pour {self.name}")
                return
            target_name = self._playable(target_name)

            is_forced = bool(transition_config and transition_config.get("force", False))

            if self.is_in_transition and not is_forced:
                if target_name == self.target_mode_name:
                    return
                if target_name == self.activ_mode:
                    self._clear_transition()
                    return
                self.logger.debug(f"(S) Transition already in progress for {self.name}, ignoring request to {mode_name}")
                return

            if transition_config is not None:
                if target_name == self.activ_mode:
                    if self.is_in_transition:
                        self._clear_transition()
                    return

                # If overriding ongoing transition (forced or interrupted)
                if self.is_in_transition and self.target_mode_name and self.target_mode_name in self.modes:
                    prev_target = self.modes[self.target_mode_name]
                    self._ask(prev_target, "on_transition_reset")
                    self._ask(prev_target, "terminate")

                self.target_mode_name = target_name

                # Pre-start the incoming mode so it processes data immediately
                if not self.modes[target_name].isActiv:
                    self._ask(self.modes[target_name], "start")

                self.dual_rgb_list.fill(0)
                self.transition_technique = str(transition_config.get("type", transition_config.get("technique", "fade_in_out")))
                self.transition_duration = float(transition_config.get("duration", 2.0))
                self.transition_start_offset = float(transition_config.get("start_offset", 0.0))
                self.transition_mode_handshake = bool(transition_config.get("mode_handshake", True))
                self._ask(self.modes.get(self.activ_mode), "on_transition_reset")
                if self.transition_mode_handshake:
                    self._ask(self.modes.get(self.target_mode_name), "on_transition_enter", 0.0)
                else:
                    self._ask(self.modes.get(self.target_mode_name), "on_transition_reset")
                self.transition_elapsed = 0.0
                self.is_in_transition = self.target_mode_name is not None
            else:
                self.execute_mode_swap(mode_name)
        else:
            self.logger.debug(f"(S) le {self.name} est bloqué et ne peut pas passer au {mode_name}")

    def force_mode(self, mode_name: str) -> None:
        """
        Forcefully change to a new mode, overriding any current state.

        Args:
            mode_name (str): The name of the target mode.
        """
        self._clear_transition(reset_timing=True)

        mode_name = self._normalize_mode_name(mode_name)
        if mode_name not in self.modes:
            self.logger.warning(f"ALERTE CE MODE :{mode_name} n'existe pas pour {self.name}")
            return

        mode_name = self._playable(mode_name)
        if mode_name == self.activ_mode:
            return

        self._swap_active_mode(mode_name)
        self.logger.debug(f"(S) le segment {self.name} change de mode pour {mode_name}")
                
                
    def get_current_mode(self) -> str:
        """
        Get the name of the currently active mode.

        Returns:
            str: The name of the active mode.
        """
        return self.activ_mode

    def get_mode_settings_catalog(self) -> List[Dict[str, Any]]:
        catalogs: List[Dict[str, Any]] = []
        for mode in list(self.modes.values()):
            if not hasattr(mode, "get_settings_catalog"):
                continue
            catalog = self._ask(mode, "get_settings_catalog")
            if isinstance(catalog, dict) and isinstance(catalog.get("settings"), list) and len(catalog["settings"]) > 0:
                catalogs.append(catalog)
        return catalogs

    def apply_mode_settings(self, mode_name: str, settings: Dict[str, Any]) -> Dict[str, Any]:
        normalized_name = self._normalize_mode_name(mode_name)
        mode = self.modes.get(normalized_name)
        if mode is None or not hasattr(mode, "apply_settings"):
            return {}
        applied = self._ask(mode, "apply_settings", settings)
        return applied if isinstance(applied, dict) else {}
         
    def block(self) -> None:
        """
        Block the segment from accepting new mode change requests.
        """
        self.isBlocked = True

    def unblock(self) -> None:
        """
        Unblock the segment, allowing it to accept mode change requests again.
        """
        self.isBlocked = False


    #Pass from user friendly name (example : power bar) to the internal name (example : Power_bar_mode)
    def _normalize_mode_name(self, mode_name: str) -> str:
        """
        Normalize a mode name, resolving legacy formatting.

        Converts old-style names (e.g., 'Power_bar_mode') to the standard 
        human-readable keys used in the modes dictionary (e.g., 'Power Bar').

        Args:
            mode_name (str): The requested mode name.

        Returns:
            str: The normalized mode name, or the original if no match was found.
        """
        mode_name = mode_name.strip()
        if mode_name in self.modes:
            return mode_name
            
        # Legacy support for "Metronome_mode", "Power_bar_mode", etc.
        for name in self.modes:
            if name.replace(" ", "").lower() == mode_name.replace("_mode", "").replace("_", "").lower():
                return name
                
        return mode_name