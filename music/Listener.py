from typing import Dict, Any, Callable, Optional
import time
import asyncio
import logging
import numpy as np

from music.AudioIngestion import AudioIngestion
from music.AudioAnalyzer import AudioAnalyzer
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from music.DyadicMetricalAudioAnalyzer import DyadicMetricalAudioAnalyzer
from music.MusicalContextEngine import MusicalContextEngine
from music.BeatPlanner import next_beat_in
from music.SoundPresence import SoundPresence
from music.MusicSignals import DisplayHold, MusicSignals, BRIDGED

logger = logging.getLogger(__name__)

# Production analyzers selectable through infos["analyzer_model"] (config/app_config.json or --model).
ANALYZER_REGISTRY = {
    "AudioAnalyzer": AudioAnalyzer,
    "MultiBandOnsetAudioAnalyzer": MultiBandOnsetAudioAnalyzer,  # main analyzer since 2026-11-27 (owner's decision)
    "DyadicMetricalAudioAnalyzer": DyadicMetricalAudioAnalyzer,  # the same plus the half-beat "sub-pulse" (main until 2026-11-27)
}
DEFAULT_ANALYZER_MODEL = "MultiBandOnsetAudioAnalyzer"

# Where each live one-frame flag lives on the analyzer (the speaker-time ones are the Listener's own delayed flags).
_TICK_ATTR = {"is_beat": "is_beat", "is_real_beat": "is_real_beat", "is_dropped_beat": "is_dropped_beat",
              "live_is_song_change": "is_song_change", "live_is_verse_chorus_change": "is_verse_chorus_change"}


def resolve_analyzer_class(spec: Any) -> Any:
    """Resolves a class or registry name to an analyzer class; unknown names warn and use the default."""
    if spec is None:
        return ANALYZER_REGISTRY[DEFAULT_ANALYZER_MODEL]
    if isinstance(spec, str):
        if spec in ANALYZER_REGISTRY:
            return ANALYZER_REGISTRY[spec]
        logger.warning(
            "Unknown analyzer model %r (available: %s); falling back to %s",
            spec, sorted(ANALYZER_REGISTRY), DEFAULT_ANALYZER_MODEL,
        )
        return ANALYZER_REGISTRY[DEFAULT_ANALYZER_MODEL]
    return spec


class Listener:
    def __init__(self, infos: Dict[str, Any], analyzer_class: Optional[Any] = None) -> None:
        self.ingestion = AudioIngestion(infos)
        
        # Resolve analyzer class: explicit parameter > infos["analyzer_class"] > infos["analyzer_model"] > default
        resolved_class = resolve_analyzer_class(
            analyzer_class or infos.get("analyzer_class") or infos.get("analyzer_model")
        )

        self.analyzer = resolved_class(self.ingestion, infos)

        # Truth-mirrored signal record (music/MusicSignals.py): shared with the analyzer, which writes its own slots.
        self._tick_signals = getattr(self.analyzer, 'signals', None)
        if self._tick_signals is None:
            self._tick_signals = MusicSignals()
            self.analyzer.signals = self._tick_signals
        # Bridged slots a research analyzer writes itself (BaseAudioAnalyzer.claimed_slots): the bridge leaves them alone.
        self._claimed = tuple(n for n in getattr(self.analyzer, 'claimed_slots', ()) if n in BRIDGED)
        self._claimed_values = [None] * len(self._claimed)
        # One-frame signals held for the display loop (begin_display_frame); inactive until the display uses it.
        self._hold, self._ticked_s = DisplayHold(), 0.0

        # Ring buffer dimensions
        lookahead = getattr(self.analyzer, 'lookahead_seconds', 0.0)
        self._ring_capacity = max(16, int(lookahead * 60 * 1.5) + 2)  # At least 16 slots, ~450 for 5s at 60fps
        nb_fft = self.ingestion.nb_of_fft_band
        nb_chroma = self.ingestion.nb_of_chroma

        # Is there any music at all; `audio_lost` is set by the audio connector when the sound card stops
        self.sound, self.audio_lost = SoundPresence(lookahead), False
        # Called after each tick with (beat now, seconds until the next one or None, is there music): connectors/Midi_beat.py
        self.on_tick: Optional[Callable[[bool, Optional[float], bool], None]] = None

        # Pre-allocated ring arrays (ZERO per-frame allocation)
        self._ring_timestamps = np.zeros(self._ring_capacity, dtype=np.float64)
        self._ring_fft_band = np.zeros((self._ring_capacity, nb_fft), dtype=np.float64)
        self._ring_chroma = np.zeros((self._ring_capacity, nb_chroma), dtype=np.float64)
        self._ring_smoothed_fft = np.zeros((self._ring_capacity, nb_fft), dtype=np.float64)
        self._ring_smoothed_chroma = np.zeros((self._ring_capacity, nb_chroma), dtype=np.float64)
        self._ring_asserved_fft = np.zeros((self._ring_capacity, nb_fft), dtype=np.float64)
        self._ring_band_proportion = np.zeros((self._ring_capacity, nb_fft), dtype=np.float64)
        self._ring_band_means = np.zeros((self._ring_capacity, nb_fft), dtype=np.float64)
        self._ring_smoothed_total_power = np.zeros(self._ring_capacity, dtype=np.float64)
        self._ring_asserved_total_power = np.zeros(self._ring_capacity, dtype=np.float64)
        self._ring_band_flux = np.zeros((self._ring_capacity, nb_fft), dtype=np.float64)
        self._ring_is_song_change = np.zeros(self._ring_capacity, dtype=bool)
        self._ring_is_verse_chorus_change = np.zeros(self._ring_capacity, dtype=bool)
        self._ring_asserved_novelty = np.zeros(self._ring_capacity, dtype=np.float64)
        self._ring_combined_novelty = np.zeros(self._ring_capacity, dtype=np.float64)
        self._ring_novelty_lm = np.zeros(self._ring_capacity, dtype=np.float64)
        self._ring_novelty_gm = np.zeros(self._ring_capacity, dtype=np.float64)
        self._ring_rhythm_salience = np.zeros(self._ring_capacity, dtype=np.float64)
        self._ring_beat_trust = np.zeros(self._ring_capacity, dtype=np.float64)
        self._prev_coarse_fft = np.zeros(nb_fft, dtype=np.float64)
        self._coarse_flux = np.zeros(nb_fft, dtype=np.float64)

        self._ring_write = self._ring_read = self._ring_count = 0  # next write, next read, valid entries

        # Delayed output state (what modes see)
        self._delayed_fft_band_values = np.zeros(nb_fft)
        self._delayed_chroma_values = np.zeros(nb_chroma)
        self._delayed_smoothed_fft_band_values = np.zeros(nb_fft)
        self._delayed_smoothed_chroma_values = np.zeros(nb_chroma)
        self._delayed_asserved_fft_band = np.zeros(nb_fft)
        self._delayed_band_proportion = np.zeros(nb_fft)
        self._delayed_band_means = np.zeros(nb_fft)
        self._delayed_band_flux = np.zeros(nb_fft)
        self._zero_delayed_numbers()

        # Musical Context Engine (6 canonical regimes, Schmitt hysteresis, crossfading)
        context_cfg = infos.get("musical_context") or infos.get("context_engine")
        self.context = MusicalContextEngine(self, config=context_cfg)

    def _zero_delayed_numbers(self) -> None:
        self._delayed_smoothed_total_power = 0.0
        self._delayed_asserved_total_power = 0.0
        self._delayed_is_song_change = False
        self._delayed_is_verse_chorus_change = False
        self._delayed_asserved_novelty = 0.0
        self._delayed_combined_novelty = 0.0
        self._delayed_novelty_lm = 0.0
        self._delayed_novelty_gm = 0.0
        self._delayed_rhythm_salience = 0.0
        self._delayed_beat_trust = 0.0

    def reset(self) -> None:
        """Resets all ring buffers, read/write pointers, delayed state, and underlying analyzer."""
        self._ring_write = self._ring_read = self._ring_count = 0
        for buf in (self._ring_timestamps, self._ring_fft_band, self._ring_chroma, self._ring_smoothed_fft,
                    self._ring_smoothed_chroma, self._ring_asserved_fft, self._ring_band_proportion,
                    self._ring_band_means, self._ring_smoothed_total_power, self._ring_asserved_total_power,
                    self._ring_band_flux, self._ring_is_song_change, self._ring_is_verse_chorus_change,
                    self._ring_asserved_novelty, self._ring_combined_novelty, self._ring_novelty_lm,
                    self._ring_novelty_gm, self._ring_rhythm_salience, self._ring_beat_trust):
            buf.fill(0)

        for d_buf in (self._delayed_fft_band_values, self._delayed_chroma_values, self._delayed_smoothed_fft_band_values,
                      self._delayed_smoothed_chroma_values, self._delayed_asserved_fft_band, self._delayed_band_proportion,
                      self._delayed_band_means, self._delayed_band_flux, self._prev_coarse_fft, self._coarse_flux):
            d_buf.fill(0)

        self._zero_delayed_numbers()

        if hasattr(self, 'context'):
            self.context.reset()
        self._tick_signals.clear()
        self._hold.reset()
        self.sound.reset()

        if hasattr(self.analyzer, 'reset'):
            self.analyzer.reset()

    frame_dt: Optional[float] = None    # seconds of music between two drawn frames (`dt` is one analyzer tick)
    def update(self, fixed_dt: Optional[float] = None) -> None:
        self._delayed_is_song_change = False
        self._delayed_is_verse_chorus_change = False

        if not hasattr(self, 'last_env_time'):
            self.last_env_time = time.time()
        
        current_time = time.time()
        if fixed_dt is not None:
            self.dt = fixed_dt
            self.fps_ratio = max(0.001, fixed_dt * 60.0)
        else:
            self.dt = current_time - self.last_env_time
            self.fps_ratio = max(0.001, self.dt * 60.0)
        self.last_env_time = current_time
        self._ticked_s += self.dt
        if not self.ingestion.useMicrophone:
            self.ingestion.apply_fake_fft(self.fps_ratio)
        self.ingestion.update_band_means_and_smoothed_values(self.fps_ratio)
        self.ingestion.asserv_fft_bands_2(self.fps_ratio)
        self.ingestion.asserv_total_power(self.fps_ratio)
        self.analyzer.update_structural_novelty(current_time, self.dt, self.fps_ratio)
        self.analyzer.detect_band_peaks(current_time, self.dt, self.fps_ratio)

        self.sound.tick(self.ingestion, self.analyzer, self.audio_lost)
        if self.on_tick is not None:
            self.on_tick(bool(self.analyzer.is_beat), None if self.sound.hush else next_beat_in(self.analyzer), self.sound.heard)
        # ---- WRITE into ring buffer (zero allocation) ----
        self._update_ring_buffers(current_time)

        # ---- READ expired entries from ring buffer ----
        lookahead = self.analyzer.lookahead_seconds
        best_idx = -1
        best_power = -1.0
        any_song_change = False
        any_verse_chorus_change = False
        expired_count = 0

        while self._ring_count > 0:
            r = self._ring_read
            if current_time - self._ring_timestamps[r] >= lookahead:
                # This entry has expired
                expired_count += 1
                power = self._ring_smoothed_total_power[r]
                if power > best_power:
                    best_power = power
                    best_idx = r
                if self._ring_is_song_change[r]:
                    any_song_change = True
                if self._ring_is_verse_chorus_change[r]:
                    any_verse_chorus_change = True
                self._ring_read = (r + 1) % self._ring_capacity
                self._ring_count -= 1
            else:
                break

        if expired_count > 0:
            np.copyto(self._delayed_fft_band_values, self._ring_fft_band[best_idx])
            np.copyto(self._delayed_chroma_values, self._ring_chroma[best_idx])
            np.copyto(self._delayed_smoothed_fft_band_values, self._ring_smoothed_fft[best_idx])
            np.copyto(self._delayed_smoothed_chroma_values, self._ring_smoothed_chroma[best_idx])
            np.copyto(self._delayed_asserved_fft_band, self._ring_asserved_fft[best_idx])
            np.copyto(self._delayed_band_proportion, self._ring_band_proportion[best_idx])
            np.copyto(self._delayed_band_means, self._ring_band_means[best_idx])
            self._delayed_smoothed_total_power = float(self._ring_smoothed_total_power[best_idx])
            self._delayed_asserved_total_power = float(self._ring_asserved_total_power[best_idx])
            np.copyto(self._delayed_band_flux, self._ring_band_flux[best_idx])
            self._delayed_is_song_change = any_song_change
            self._delayed_is_verse_chorus_change = any_verse_chorus_change
            self._delayed_asserved_novelty = float(self._ring_asserved_novelty[best_idx])
            self._delayed_combined_novelty = float(self._ring_combined_novelty[best_idx])
            self._delayed_novelty_lm = float(self._ring_novelty_lm[best_idx])
            self._delayed_novelty_gm = float(self._ring_novelty_gm[best_idx])
            self._delayed_rhythm_salience = float(self._ring_rhythm_salience[best_idx])
            self._delayed_beat_trust = float(self._ring_beat_trust[best_idx])

        if hasattr(self, 'context'):
            self.context.update(self.dt)
            self._bridge_signals()
            self.context._hold_events()
            self._hold.hold(self, self._tick_signals)

    def begin_display_frame(self) -> None:
        """Called once per display frame, before the modes draw: makes every one-frame signal that fired since
        the previous frame visible for this frame. Without it a signal lasting one 1/60 s tick is missed by a
        30 FPS reader about half the time."""
        self._hold.publish(self._tick_signals)
        self.frame_dt, self._ticked_s = max(1e-4, self._ticked_s), 0.0
        self.context._publish_events()

    def tap_beat(self, at: Optional[float] = None) -> Optional[Dict[str, Any]]:
        """The Tap key, pressed at `at` (time.time(); now when missing). Returns how many presses count, whether the
        tapped beat is in use and its tempo; None when the sound is not live (music/LiveBeatPlanner.py)."""
        tap = self._tap()
        if tap is None:
            return None
        now = time.time()
        tap.press(at if at is not None and 0.0 <= now - at < 1.0 else now)
        return self.tap_status()

    def tap_status(self) -> Optional[Dict[str, Any]]:
        """What tap_beat() returns, without a press."""
        tap = self._tap()
        return None if tap is None else tap.status()

    def auto_beat(self) -> bool:
        """Back from the tapped beat to the guessed one. False when the sound is not live."""
        tap = self._tap()
        if tap is not None:
            tap.release()
        return tap is not None

    def _tap(self) -> Any:
        return getattr(getattr(self.analyzer, '_beats', None), 'tap', None)

    def _tick(self, name: str) -> bool:
        """A one-frame flag on the current analyzer tick (its property may show the value held for the display)."""
        if name == "is_song_change":
            return self._delayed_is_song_change
        if name == "is_verse_chorus_change":
            return self._delayed_is_verse_chorus_change
        return bool(getattr(self.analyzer, _TICK_ATTR[name], False))

    def _flag(self, name: str) -> bool:
        return self._hold.shown[name] if self._hold.active else self._tick(name)

    @property
    def signals(self) -> MusicSignals:
        """The truth-mirrored record: as held for the display once it runs, else as of the current tick."""
        return self._hold.signals if self._hold.active else self._tick_signals

    def _bridge_signals(self) -> None:
        """Fills the truth-mirrored slots that an existing speaker-time signal already expresses (MusicSignals.BRIDGED)."""
        s, ctx, claimed, kept = self._tick_signals, self.context, self._claimed, self._claimed_values
        for i in range(len(claimed)):               # empty on the installation
            kept[i] = getattr(s, claimed[i])
        s.beat = self._tick('is_beat')              # the tick's own value: the display's held view is built from this record
        s.bpm = self.bpm
        s.silence = ctx.is_silent
        s.drop = ctx._is_drop_impact
        s.buildup = ctx.is_buildup
        for i in range(len(claimed)):
            setattr(s, claimed[i], kept[i])

    def _update_ring_buffers(self, current_time: float) -> None:
        """Writes current audio and analysis metrics into pre-allocated circular ring arrays."""
        w = self._ring_write
        self._ring_timestamps[w] = current_time
        self._ring_fft_band[w, :] = self.ingestion.fft_band_values
        self._ring_chroma[w, :] = self.ingestion.chroma_values
        self._ring_smoothed_fft[w, :] = self.ingestion.smoothed_fft_band_values
        self._ring_smoothed_chroma[w, :] = self.ingestion.smoothed_chroma_values
        self._ring_asserved_fft[w, :] = self.ingestion.asserved_fft_band
        self._ring_band_proportion[w, :] = self.ingestion.band_proportion
        self._ring_band_means[w, :] = self.ingestion.band_means
        self._ring_smoothed_total_power[w] = self.ingestion.smoothed_total_power
        self._ring_asserved_total_power[w] = self.ingestion.asserved_total_power
        nb_fft = self.ingestion.nb_of_fft_band
        # Contract: band_flux is the 16-band Mel half-wave-rectified onset flux. Fine-resolution analyzers
        # (e.g. 32 bands) expose a different width, so derive the coarse flux directly from ingestion.
        analyzer_flux = getattr(self.analyzer, 'band_flux', None)
        np.subtract(self.ingestion.fft_band_values, self._prev_coarse_fft, out=self._coarse_flux)
        np.maximum(self._coarse_flux, 0.0, out=self._coarse_flux)
        np.copyto(self._prev_coarse_fft, self.ingestion.fft_band_values)
        if analyzer_flux is not None and len(analyzer_flux) == nb_fft:
            self._ring_band_flux[w, :] = analyzer_flux
        else:
            self._ring_band_flux[w, :] = self._coarse_flux
        self._ring_is_song_change[w] = getattr(self.analyzer, 'is_song_change', False)
        self._ring_is_verse_chorus_change[w] = getattr(self.analyzer, 'is_verse_chorus_change', False)
        self._ring_asserved_novelty[w] = getattr(self.analyzer, 'asserved_novelty', 0.0)
        self._ring_combined_novelty[w] = getattr(self.analyzer, 'combined_novelty', 0.0)
        nov_det = getattr(self.analyzer, 'novelty_detector', None)
        self._ring_novelty_lm[w] = float(getattr(nov_det, 'novelty_lm', 0.0))
        self._ring_novelty_gm[w] = float(getattr(nov_det, 'novelty_gm', 0.0))
        self._ring_rhythm_salience[w] = float(getattr(self.analyzer, 'live_rhythm_salience', 1.0))
        raw_trust = float(getattr(self.analyzer, 'live_beat_trust', getattr(self.analyzer, 'confidence_score', 0.0)))
        self._ring_beat_trust[w] = max(0.0, min(1.0, raw_trust))

        self._ring_write = (w + 1) % self._ring_capacity
        if self._ring_count < self._ring_capacity:
            self._ring_count += 1
        else:
            self._ring_read = (self._ring_read + 1) % self._ring_capacity

    # ==========================================
    # FACADE PROPERTIES FOR MODES AND CONNECTORS
    # ==========================================

    # 1. Ingestion properties
    @property
    def sound_heard(self) -> bool: return self.sound.heard

    @property
    def fft_band_values(self): return self._delayed_fft_band_values
    @fft_band_values.setter
    def fft_band_values(self, val): self.ingestion.fft_band_values = val

    @property
    def chroma_values(self): return self._delayed_chroma_values
    @chroma_values.setter
    def chroma_values(self, val): self.ingestion.chroma_values = val

    @property
    def nb_of_fft_band(self): return self.ingestion.nb_of_fft_band

    @property
    def smoothed_fft_band_values(self): return self._delayed_smoothed_fft_band_values

    @property
    def smoothed_chroma_values(self): return self._delayed_smoothed_chroma_values

    @property
    def asserved_fft_band(self): return self._delayed_asserved_fft_band

    @property
    def band_proportion(self): return self._delayed_band_proportion

    @property
    def smoothed_total_power(self): return self._delayed_smoothed_total_power

    @property
    def asserved_total_power(self): return self._delayed_asserved_total_power

    @property
    def live_asserved_total_power(self) -> float:
        val = getattr(self.ingestion, 'asserved_total_power', 0.0) if self.ingestion is not None else 0.0
        return float(val) if val is not None else 0.0

    @property
    def dynamic_audio_latency(self): return self.ingestion.dynamic_audio_latency
    @dynamic_audio_latency.setter
    def dynamic_audio_latency(self, val): self.ingestion.dynamic_audio_latency = val

    @property
    def sensi(self): return self.ingestion.sensi
    @sensi.setter
    def sensi(self, val): self.ingestion.sensi = val

    @property
    def luminosite(self): return self.ingestion.luminosite
    @luminosite.setter
    def luminosite(self, val): self.ingestion.luminosite = val

    @property
    def band_means(self): return self._delayed_band_means

    # 2. Analyzer properties
    @property
    def band_flux(self): return self._delayed_band_flux

    @property
    def beat_count(self): return self.analyzer.beat_count

    @property
    def beat_phase(self): return self.analyzer.beat_phase

    @property
    def is_beat(self): return self._flag('is_beat')

    @property
    def is_real_beat(self): return self._flag('is_real_beat')

    @property
    def is_dropped_beat(self): return self._flag('is_dropped_beat')

    @property
    def beat_tag(self): return getattr(self.analyzer, 'current_beat_tag', 'Bass/Kick')

    @property
    def beat_confidence(self): return getattr(self.analyzer, 'confidence_score', 0.0)

    @property
    def flywheel_status(self): return getattr(self.analyzer, 'flywheel_status', 'coasting')

    @property
    def is_song_change(self): return self._flag('is_song_change')

    @property
    def is_verse_chorus_change(self): return self._flag('is_verse_chorus_change')
    
    @property
    def live_is_song_change(self): return self._flag('live_is_song_change')
    
    @property
    def live_is_verse_chorus_change(self): return self._flag('live_is_verse_chorus_change')

    @property
    def asserved_novelty(self): return self._delayed_asserved_novelty

    @property
    def combined_novelty(self): return self._delayed_combined_novelty

    @property
    def live_asserved_novelty(self): return getattr(self.analyzer, 'asserved_novelty', 0.0)

    @property
    def live_combined_novelty(self): return getattr(self.analyzer, 'combined_novelty', 0.0)
    
    @property
    def novelty_lm(self): return self._delayed_novelty_lm

    @property
    def novelty_gm(self): return self._delayed_novelty_gm

    @property
    def bpm(self): return getattr(self.analyzer, 'effective_bpm', self.analyzer.bpm)

    @property
    def standalone_bpm(self): return self.analyzer.standalone_bpm

    @property
    def standalone_phase(self): return self.analyzer.standalone_phase

    @property
    def rhythm_salience(self): return float(self._delayed_rhythm_salience)

    @property
    def live_rhythm_salience(self): return float(getattr(self.analyzer, 'live_rhythm_salience', 1.0))

    @property
    def beat_trust(self) -> float: return float(self._delayed_beat_trust)

    @property
    def live_beat_trust(self) -> float:
        raw = float(getattr(self.analyzer, 'live_beat_trust', getattr(self.analyzer, 'confidence_score', 0.0)))
        return max(0.0, min(1.0, raw))

    @property
    def salience_gradient(self) -> float:
        return float(self.context.salience_gradient)

    @property
    def power_gradient(self) -> float:
        val = getattr(self.context, 'power_gradient', 0.0) if self.context is not None else 0.0
        return float(val) if val is not None else 0.0

    def process_raw_audio(self, audio_data: np.ndarray) -> None:
        self.ingestion.process_raw_audio(audio_data)



