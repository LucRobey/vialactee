"""
Hyper Strobe Mode
Kinetic strobe and pulse effect gated on verified acoustic beats when rhythm-locked,
with smooth fallback to spectral flux peaks and continuous breathing glow when the beat tracker is lost.
Never branches on ctx.scene (eliminating the 1.5s DROP_IMPACT whiteout and fake BUILDUP auto-strobe).
Zero runtime heap allocations.

Heard signals (listener.signals, through utils/heard.py): kick, kick_present, no_beat; none of them is
rated by the owner yet. It strobes on the heard kick and no longer on predicted beats; while the kick is
away, sound onsets give half-strength flashes over a breathing glow. Heard-kick flashes are at least 0.34 s apart.
While `kick` is empty the mode behaves as it did without them.

Since 2027-01-01 (owner's choice in the choreography lab): The kick strobes in one colour and the snare in another; they share one ration, a flash every 0.4 s at most.

Signals read from listener.signals, each with a fallback for when the slot is empty:
None of these signals is rated by the owner yet (docs/contracts/music_analyzer_contract.md, section 6.1, rule 6).

    snare   fallback: only the kick strobes, as today
    kick, kick_present, no_beat   through utils/heard.py
"""
from typing import List, Dict, Any
import math
import numpy as np
import modes.Mode as Mode
from utils.heard import Heard

FLASH_GAP_S: float = 0.4

BREAK_FLASH: float = 0.5    # strength of a flash on a sound onset while the kick is away


class Hyper_strobe_mode(Mode.Mode):
    """Discrete transient strobe gated on verified beats, drop_hit, or spectral flux peaks.

    Lead: transient (is_real_beat counts as an event). Secondary: none. Macro: decay via mood_trail.
    """
    FRAME_DT: bool = True
    LEAD = "transient"
    SECONDARY = ()

    def get_settings_schema(self) -> List[Dict[str, Any]]:
        band_count = getattr(self.listener, "nb_of_fft_band", 16) if self.listener is not None else 16
        band_options = [
            {"label": f"Band {band_index + 1}", "value": band_index}
            for band_index in range(band_count)
        ]
        return [
            {
                "key": "fluxThreshold",
                "label": "Trigger Threshold",
                "control": "slider",
                "valueType": "number",
                "min": 0.0,
                "max": 1.0,
                "step": 0.05,
                "default": 0.7,
                "attr": "flux_threshold",
            },
            {
                "key": "decayRatio",
                "label": "Decay",
                "control": "slider",
                "valueType": "number",
                "min": 0.01,
                "max": 1.0,
                "step": 0.05,
                "default": 0.3,
                "attr": "decay_ratio",
            },
            {
                "key": "listenBand",
                "label": "Trigger Band",
                "control": "list",
                "valueType": "number",
                "integer": True,
                "default": 1,
                "options": band_options,
                "attr": "listen_band",
            },
        ]

    def __init__(self, name: str, segment_name: str, listener: Any, leds: Any, indexes: List[int], rgb_list: np.ndarray, infos: Dict[str, Any]):
        super().__init__(name, segment_name, listener, leds, indexes, rgb_list, infos)
        self.heard = Heard(self)
        self._since_flash: float = 10.0
        self._by_snare: bool = False
        self._snare: float = 0.0

        self.flux_threshold = float(infos.get("strobe_flux_threshold", 0.7))
        self.decay_ratio = float(infos.get("strobe_decay_ratio", 0.3))
        self.listen_band = int(infos.get("strobe_listen_band", 1))
        self.pulse_phase: float = 2.0 * math.pi * self.segment_phase_offset

        # Pre-allocated scratch color vectors (ZERO runtime heap allocation)
        self.strobe_color: np.ndarray = np.zeros(3, dtype=np.float64)
        self.glow_color: np.ndarray = np.zeros(3, dtype=np.float64)

    def run(self) -> None:
        if self.nb_of_leds <= 0:
            return
        self.heard.update()
        heard = self.heard
        sig = getattr(self.listener, "signals", None)
        self._snare = float(getattr(sig, "snare", None) or 0.0)
        self._since_flash += self.dt

        ctx = getattr(self.listener, "context", None)
        mood = self.mood_colors
        effective_decay = float(np.clip(self.decay_ratio / max(0.5, self.mood_trail), 0.02, 0.95))

        band_flux = getattr(self.listener, "band_flux", None)
        flux_val = 0.0
        if band_flux is not None and 0 <= self.listen_band < len(band_flux):
            flux_val = float(band_flux[self.listen_band])

        if ctx is not None:
            if ctx.is_silent:
                self.fade_to_black_segment_vectorized(effective_decay, 0, self.nb_of_leds - 1)
                return

            is_real = bool(ctx.is_real_beat)
            trust = float(ctx.beat_trust)
            energy = float(ctx.energy)
            tension = float(ctx.tension)
            lock = self.rhythm_lock

            # 1. Gate hard strobe flash on verified real beat (or 1-frame drop_hit / strong flux peak)
            beat_trigger = (is_real and (trust > 0.35 or lock > 0.35)) or self.drop_hit
            flux_trigger = flux_val > (self.flux_threshold * (0.45 + 0.55 * lock))
            trigger = beat_trigger or flux_trigger
            gain = 1.0
            if heard.knows:
                self._by_snare = self._snare > 0.0
                kicked = heard.hit or self.drop_hit or self._by_snare
                onset = heard.drumless and flux_trigger
                trigger = (kicked or onset) and self._since_flash >= FLASH_GAP_S
                gain = 1.0 if kicked else BREAK_FLASH

            if trigger:
                self._since_flash = 0.0
                accent_blend = float(np.clip(0.6 * tension + self.mood_accent, 0.0, 1.0))
                hi = self.highlight_color
                beat_tag = "Bass/Kick" if heard.hit else str(getattr(self.listener, "beat_tag", "Bass/Kick"))
                if beat_tag == "Snare/Mid":
                    tag_col = mood[1]
                    tag_w = max(0.45, accent_blend)
                elif beat_tag == "Hi-hat/Cymbal":
                    tag_col = mood[2]
                    tag_w = max(0.55, accent_blend)
                else:
                    tag_col = mood[2]
                    tag_w = accent_blend
                if heard.knows:                     # one colour per drum
                    tag_col, tag_w = (mood[1], 1.0) if self._by_snare else (mood[0], 1.0)
                for c in range(3):
                    self.strobe_color[c] = gain * ((1.0 - tag_w) * float(hi[c]) + tag_w * float(tag_col[c]))
                self.smooth_segment_vectorized(1.0, 0, self.nb_of_leds - 1, self.strobe_color)
            elif (lock < 0.45 or heard.drumless) and energy > 0.05:
                # 2. When the flywheel is lost, breathe smoothly with acoustic energy so the mode never dies
                self.pulse_phase = (self.pulse_phase + self.dt * 3.0 * self.mood_pace) % (2.0 * math.pi)
                breath = 0.5 + 0.5 * math.sin(self.pulse_phase)
                glow_level = (1.0 - lock * heard.here) * energy * (0.12 + 0.25 * breath)
                m0 = mood[0]
                for c in range(3):
                    self.glow_color[c] = float(m0[c]) * glow_level
                self.smooth_segment_vectorized(0.35, 0, self.nb_of_leds - 1, self.glow_color)
            else:
                self.fade_to_black_segment_vectorized(effective_decay, 0, self.nb_of_leds - 1)
        else:
            if flux_val > self.flux_threshold:
                self.smooth_segment_vectorized(1.0, 0, self.nb_of_leds - 1, self.highlight_color)
            else:
                self.fade_to_black_segment_vectorized(effective_decay, 0, self.nb_of_leds - 1)
