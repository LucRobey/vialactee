"""
StructuralNoveltyDetector.py - Structural Music Event & Novelty Detection Engine.

Announces a new part of the music when Short-Term Memory (STM) moves away from Long-Term Memory (LTM),
on asserved self-adjusting envelopes, and a new song after a silence.
"""

from typing import List, Optional
import numpy as np

from music.RhythmConfig import RhythmConfig


class StructuralNoveltyDetector:
    """
    Tracks timbral and energetic novelty across time, maintaining self-adjusting
    envelopes (Local Max & Global Max) to trigger structural musical events.
    """

    def __init__(self, nb_fft_bands: int = 8, config: Optional[RhythmConfig] = None) -> None:
        self.nb_fft_bands = nb_fft_bands
        self.config = config if config is not None else RhythmConfig()

        # Short-Term and Long-Term Memory (STM / LTM)
        self.stm_timbre = np.zeros(self.nb_fft_bands)
        self.ltm_timbre = np.zeros(self.nb_fft_bands)
        self.stm_power = 0.0
        self.ltm_power = 0.0

        # Asserved Envelopes
        self.novelty_lm = 0.5
        self.novelty_gm = 0.5
        self.asserved_novelty = 0.0
        self.combined_novelty = 0.0

        # Event History & Cooldowns
        self.song_changes_times: List[float] = []
        self.structural_changes_times: List[float] = []
        self.last_structural_change_time = 0.0

        # Silence Detection
        self.silence_frames = 0
        self.silence_threshold_frames = int(self.config.silence_threshold_seconds * 60)

        # Output Triggers (1-frame pulses)
        self.is_verse_chorus_change = False
        self.is_song_change = False

        # Warmup and startup initialization
        self.warmup_frames_total = int(getattr(self.config, 'structural_warmup_frames', 60))
        self._warmup_frames_remaining = self.warmup_frames_total
        self._is_first_frame = True

    def reset(self) -> None:
        """Resets memory envelopes, event history, and warmup countdown."""
        self.stm_timbre.fill(0.0)
        self.ltm_timbre.fill(0.0)
        self.stm_power = 0.0
        self.ltm_power = 0.0
        self.novelty_lm = 0.5
        self.novelty_gm = 0.5
        self.asserved_novelty = 0.0
        self.combined_novelty = 0.0
        self.song_changes_times.clear()
        self.structural_changes_times.clear()
        self.last_structural_change_time = 0.0
        self.silence_frames = 0
        self.is_verse_chorus_change = False
        self.is_song_change = False
        self._warmup_frames_remaining = self.warmup_frames_total
        self._is_first_frame = True

    def update(
        self,
        current_timbre: np.ndarray,
        current_power: float,
        current_time: float,
        dt: float,
        fps_ratio: float,
        sound_db: Optional[float] = None
    ) -> None:
        """
        Processes instantaneous timbre and power to update memory envelopes
        and detect structural events. `sound_db` is the level of the sound input, None when nothing listens to one.
        """
        # 0. First-frame dynamic timestamp anchoring
        if self._is_first_frame:
            self.last_structural_change_time = current_time
            self._is_first_frame = False

        # 1. Reset per-frame triggers
        self.is_verse_chorus_change = False
        self.is_song_change = False

        in_warmup = self._warmup_frames_remaining > 0
        if in_warmup:
            self._warmup_frames_remaining -= 1

        # 2. Update Short-Term and Long-Term Memory (STM/LTM)
        stm_retention = self.config.stm_retention_base ** fps_ratio
        ltm_retention = self.config.ltm_retention_base ** fps_ratio

        self.stm_timbre = stm_retention * self.stm_timbre + (1 - stm_retention) * current_timbre
        self.ltm_timbre = ltm_retention * self.ltm_timbre + (1 - ltm_retention) * current_timbre

        self.stm_power = stm_retention * self.stm_power + (1 - stm_retention) * current_power
        self.ltm_power = ltm_retention * self.ltm_power + (1 - ltm_retention) * current_power

        # 3. Calculate Distance / Novelty Metrics
        timbral_novelty = float(np.linalg.norm(self.stm_timbre - self.ltm_timbre))
        power_novelty = float(np.abs(self.stm_power - self.ltm_power) / (self.ltm_power + 1.0))
        self.combined_novelty = timbral_novelty + (power_novelty * self.config.power_novelty_weight)

        # 4. Asserved Envelope Tracking
        if self.combined_novelty >= self.novelty_lm:
            self.novelty_lm = self.combined_novelty
        else:
            self.novelty_lm = max(
                self.config.novelty_lm_floor,
                self.novelty_lm * (self.config.novelty_lm_decay ** fps_ratio)
            )

        if self.combined_novelty >= self.novelty_gm:
            self.novelty_gm = 1.01 * self.combined_novelty
        else:
            self.novelty_gm *= 1 + (0.005 * fps_ratio) * (
                (self.novelty_lm / max(0.001, self.novelty_gm)) - 0.9
            )

        safe_gm = max(0.01, self.novelty_gm)
        target_asserved = self.combined_novelty / safe_gm
        self.asserved_novelty += min(1.0, 0.4 * fps_ratio) * (target_asserved - self.asserved_novelty)

        # 5. Event Classification
        # A. New part: the sound differs clearly from the last seconds. The start of another song mixed over this one
        #    looks the same, so it is a new part too (measured: work_history/2026-12-26_new_song.md).
        if (self.asserved_novelty > self.config.section_novelty_asserved_th and not in_warmup
                and (current_time - self.last_structural_change_time) > self.config.structural_cooldown_seconds):
            self.structural_changes_times.append(current_time)
            self.last_structural_change_time = current_time
            self.is_verse_chorus_change = True
            self.novelty_gm = self.combined_novelty * self.config.gm_shock_multiplier
            self.asserved_novelty = 0.0
            self.ltm_timbre = np.copy(self.stm_timbre)
            self.ltm_power = self.stm_power

        # B. New song: only after a silence, once per silence
        if sound_db is None:
            quiet = current_power < self.config.silence_power_threshold
        else:
            quiet = sound_db < self.config.silence_db
        self.silence_frames = self.silence_frames + 1 if quiet else 0

        if self.silence_frames == self.silence_threshold_frames:
            if (
                len(self.song_changes_times) == 0
                or (current_time - self.song_changes_times[-1]) > self.config.silence_cooldown_seconds
            ):
                self.song_changes_times.append(current_time)
                self.last_structural_change_time = current_time
                self.is_song_change = True
                self.is_verse_chorus_change = False
