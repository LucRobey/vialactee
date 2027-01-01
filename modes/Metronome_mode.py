"""
Metronome Mode
Rhythm visualization lock-stepped to the Anticipation Flywheel beat tracker when confident,
and smoothly crossfading into continuous acoustic breathing when beat tracking is lost.
Never branches on ctx.scene. Fades to black in silence. Zero runtime heap allocations.

Heard signals (listener.signals, through utils/heard.py): kick, kick_present, no_beat; none of them is
rated by the owner yet. Without a beat the metronome stops ticking and breathes with the loudness; while the
kick is away its ticks are softer.
While `kick` is empty the mode behaves as it did without them.

Since 2027-01-01 (owner's choice in the choreography lab): The bright tick falls on the first beat of the bar instead of every other beat.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    bar_position   fallback (empty, or 0 = unknown): every other beat, as today
"""
from typing import List, Dict, Any
import math
import numpy as np
import modes.Mode as Mode
from utils.heard import Heard

BREAK_TICK: float = 0.45    # strength of a tick while the kick is away, against normal


class Metronome_mode(Mode.Mode):
    """Pure rhythmic clock pulsing with the Anticipation Flywheel.

    Lead: beat (metronomic pulse). Secondary: none. Macro: accent color.
    """
    FRAME_DT: bool = True
    LEAD = "beat"
    SECONDARY = ()

    def get_settings_schema(self) -> List[Dict[str, Any]]:
        return [
            {
                "key": "brightnessMultiplier",
                "label": "Brightness",
                "control": "slider",
                "valueType": "number",
                "min": 0.2,
                "max": 2.0,
                "step": 0.1,
                "default": 1.0,
                "attr": "brightness_multiplier",
            },
            {
                "key": "alternateSubBeats",
                "label": "Alternate Sub-Beats",
                "control": "switch",
                "valueType": "boolean",
                "default": True,
                "attr": "alternate_sub_beats",
            },
            {
                "key": "accentColor",
                "label": "Accent Color",
                "control": "list",
                "valueType": "string",
                "default": "blue",
                "options": [
                    {"label": "Blue", "value": "blue"},
                    {"label": "Purple", "value": "purple"},
                    {"label": "Red", "value": "red"},
                    {"label": "Green", "value": "green"},
                ],
                "attr": "accent_color",
            },
        ]

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any, indexes: List[int], rgb_list: np.ndarray, infos: Dict[str, Any]):
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)
        self.heard = Heard(self)
        self.brightness_multiplier = float(infos.get("metronome_brightness", 1.0))
        self.alternate_sub_beats = bool(infos.get("metronome_alternate_sub_beats", True))
        self.accent_color = str(infos.get("metronome_accent_color", "blue"))
        self.breath_phase: float = 2.0 * math.pi * self.segment_phase_offset

        # Pre-allocated scratch color vectors (ZERO runtime heap allocation)
        self.base_color: np.ndarray = np.zeros(3, dtype=np.float64)
        self.active_color: np.ndarray = np.zeros(3, dtype=np.float64)
        self.custom_accents: Dict[str, np.ndarray] = {
            "blue": np.array([0.0, 100.0, 255.0], dtype=np.float64),
            "purple": np.array([180.0, 0.0, 255.0], dtype=np.float64),
            "red": np.array([255.0, 30.0, 0.0], dtype=np.float64),
            "green": np.array([57.0, 255.0, 20.0], dtype=np.float64),
        }

    def _bright_tick(self, count: int) -> bool:
        """The first beat of the bar; every other beat while the bar is not known."""
        position = getattr(getattr(self.listener, "signals", None), "bar_position", None)
        return int(position) == 1 if position else count % 2 == 0

    def run(self) -> None:
        if self.nb_of_leds <= 0:
            return
        self.heard.update()

        ctx = getattr(self.listener, "context", None)
        phase = float(getattr(self.listener, "beat_phase", 0.0))
        count = int(getattr(self.listener, "beat_count", 0))
        mood = self.mood_colors

        if ctx is not None:
            if ctx.is_silent:
                self.fade_to_black_segment_vectorized(0.20, 0, self.nb_of_leds - 1)
                return

            lock = self.rhythm_lock * self.heard.beat
            energy = float(ctx.energy)

            # Continuous blend between punchy metronome envelope and smooth acoustic breathing
            self.breath_phase = (self.breath_phase + self.dt * 2.5 * self.mood_pace) % (2.0 * math.pi)
            sharpness = (1.2 + 2.6 * lock) * self.mood_sharpness
            flash_env = (max(0.0, 1.0 - (phase * 2.0))) ** sharpness
            sine_breath = 0.5 * (1.0 + math.sin(self.breath_phase))
            acoustic_env = energy * (0.45 + 0.55 * sine_breath)
            tick = flash_env * (BREAK_TICK + (1.0 - BREAK_TICK) * self.heard.here)
            effective_val = max(0.0, min(1.0, lock * tick + (1.0 - lock) * acoustic_env))

            if self._bright_tick(count) or not self.alternate_sub_beats:
                self.base_color[:] = self.highlight_color
            else:
                custom = self.custom_accents.get(self.accent_color)
                if custom is not None:
                    m2 = mood[2]
                    for c in range(3):
                        self.base_color[c] = 0.65 * float(m2[c]) + 0.35 * float(custom[c])
                else:
                    self.base_color[:] = mood[2]

            np.multiply(self.base_color, min(1.0, effective_val * self.brightness_multiplier), out=self.active_color)
            self.smooth_segment_vectorized(0.85, 0, self.nb_of_leds - 1, self.active_color)
        else:
            flash_env = (max(0.0, 1.0 - (phase * 2.0))) ** 1.5
            if count % 2 == 0 or not self.alternate_sub_beats:
                self.base_color[:] = self.highlight_color
            else:
                self.base_color[:] = self.custom_accents.get(self.accent_color, mood[2])
            np.multiply(self.base_color, min(1.0, flash_env * self.brightness_multiplier), out=self.active_color)
            self.smooth_segment_vectorized(0.85, 0, self.nb_of_leds - 1, self.active_color)
