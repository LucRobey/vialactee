---
name: vialactee-dsp-engine
description: Rules, mathematical foundations, and guidelines for modifying audio ingestion, DSP matrix transformations, beat tracking, the Anticipation Flywheel (Oracle) and the signal record listener.signals in AudioIngestion.py, MultiBandOnsetAudioAnalyzer.py, DyadicMetricalAudioAnalyzer.py, BandKickSignals.py, BrightnessSignal.py, LoudnessSignal.py, FullnessSignal.py, KickLevelSignal.py, TempoOctaveJudge.py, MusicSignals.py, comb_kernels.py, AudioAnalyzer.py, StructuralNoveltyDetector.py, RhythmConfig.py, and Listener.py.
---

# Vialactée DSP & Beat Tracking Engine Skill

Use this skill whenever modifying audio analysis algorithms, FFT filtering, tempo estimation, beat prediction, rhythmic phase synchronization, or structural novelty detection in `music/AudioIngestion.py`, `music/MultiBandOnsetAudioAnalyzer.py`, `music/DyadicMetricalAudioAnalyzer.py`, `music/BandKickSignals.py`, `music/BrightnessSignal.py`, `music/LoudnessSignal.py`, `music/FullnessSignal.py`, `music/KickLevelSignal.py`, `music/TempoOctaveJudge.py`, `music/MusicSignals.py`, `music/comb_kernels.py`, `music/AudioAnalyzer.py`, `music/StructuralNoveltyDetector.py`, `music/RhythmConfig.py`, `music/Listener.py`, `connectors/Local_Microphone.py`, or `connectors/Local_AudioFile.py`.

## Core Guidelines & Invariants

### 1. Vectorized DSP Front-End (No Slow Python Loops)
* All audio analysis must be executed via compiled `numpy` matrices and C-level vectorized operations (`np.dot`, `np.fft.rfft`, `np.convolve`).
* Mel filterbanks and Chromagram transformations use pre-computed transformation matrices. Do not calculate per-bin filters on the fly.
* **Dual-Resolution Mel Invariant:** `AudioIngestion.py` computes a 16-band filterbank (`fft_band_values`, `nb_of_fft_band`) consumed by visual modes, and a 32-band filterbank (`multiband_fft_values`) consumed by the rhythm analyzers (`MultiBandOnsetAudioAnalyzer`, and `DyadicMetricalAudioAnalyzer` built on it). Do not reduce the 16-band array size, as visual modes in `modes/` rely on it.
* Maintain ADSR envelopes natively in vector form across all 16 frequency bands and 12 chromagram bins.

### 2. Zero-Division & Floating-Point Safeguards
* In complete silence (or when audio devices disconnect), audio signals can drop to absolute zero.
* **NEVER** divide by sum/mean/variance without asserting `np.where(denom == 0, 1.0, denom)` or adding $\epsilon = 1e-9$ safety floors (e.g., `safe_gm = max(self.total_power_gm, 1e-9)` in `AudioIngestion.asserv_total_power`).
* Ensure all float normalization operations clamp output arrays to $[0.0, 1.0]$.

### 3. Dynamic Latency Calibration
* Do not introduce static latency numbers. Always preserve the dynamic latency equation linking `sounddevice`'s `time_info.inputBufferAdcTime` to the 4096-sample Hanning window center.
* Synchronize capture timestamps strictly within `audio_lock` in `Local_Microphone` to prevent phase jitter race conditions.
* The analyzer is ticked by the audio: one `listener.update(fixed_dt=1/60)` per 735 samples, in `Local_Microphone.step_analyzer` (live sound, since 2026-11-27) and `Local_AudioFile.advance_ingest_frame` (audio file). The connector sets `listener.is_externally_clocked = True`, and the 30 FPS display loop (`core/Mode_master.update`) then does not call `listener.update()`. It ticks the listener itself only while no audio source is running (stream not started or disconnected). Never make the analyzer's time depend on the display rate.

### 4. Multi-Band Separation, Oracle Flywheel & Phase Projection
* Production beat tracking (`MultiBandOnsetAudioAnalyzer.py`, the main analyzer since 2026-11-27; `DyadicMetricalAudioAnalyzer.py` adds a half-beat sub-pulse on top and stays selectable) separates 32-band onset derivatives into 4 instrument streams: Kick ($y_{\text{kick}}$), Snare ($y_{\text{snare}}$), Hi-hat ($y_{\text{hat}}$), and Mid-melodic ($y_{\text{mid}}$).
* Kick-conditioned anti-phase disambiguation ($K_{\text{anti}} > 1.25 \cdot K_1$) prevents 180° upbeat phase locking on synth-heavy tracks.
* Standalone compiled `music/comb_kernels.py` builds the dense pulse template bank for sub-millisecond class correlation without external dependencies.
* Phase estimation is back-projected to speaker time ($T_{\text{speaker}}$).
* Flywheel and onset detection thresholds are centralized in `music/RhythmConfig.py`.
* Consult [`docs/architecture/rhythm_engine.md`](../../../docs/architecture/rhythm_engine.md) and [`docs/contracts/music_analyzer_contract.md`](../../../docs/contracts/music_analyzer_contract.md) for complete mathematical definitions, Logarithmic Base-Tempo (LBT) octave folding, and dropout immunity rules.

### 5. Structural Novelty Separation
* Structural music events (Verse/Chorus boundaries, Seamless Crossfades, Silence Drops) are managed by `music/StructuralNoveltyDetector.py`.
* Macro-structure tension is computed from Short-Term Memory (STM) vs Long-Term Memory (LTM) Euclidean distance and asserved dynamically via Local Max / Global Max decay envelopes.

### 6. Listener Facade Contract & Zero-Allocation Delay Buffer
* `Listener.py` manages a pre-allocated 2D/1D NumPy circular ring buffer (zero heap allocations per frame) that aligns real-time spectral data with delayed beat triggers.
* Any new property added to `AudioIngestion`, `AudioAnalyzer`, or `StructuralNoveltyDetector` must be exposed via delayed properties in `Listener.py` so visual modes receive time-aligned metrics.
* **One-frame rule:** a signal that is true for one analyzer tick (`is_beat`, `is_real_beat`, `is_dropped_beat`, the song and section change flags, `context.is_real_beat`, `context.is_drop_impact`, the event slots of `listener.signals`) would be missed by the display, which looks every other tick. `Listener.update()` remembers it after each tick (`DisplayHold.hold`, `context._hold_events`), and `core/Mode_master.update()` calls `listener.begin_display_frame()` once per frame, before the modes draw, to show what fired since the previous frame. Each event is seen for exactly one display frame, up to 33 ms late; `beat_phase` has no such delay. A new one-frame flag must be added to `FLAGS` (or, for a slot, to `EVENTS`) in `music/MusicSignals.py`, given its entry in `_TICK_ATTR` of `music/Listener.py`, and read through `Listener._flag`, or the display will miss it. Until `begin_display_frame()` has been called once, readers get the tick values (benchmarks and studios read every tick). Contract: section 1.1 of `music_analyzer_contract.md`.

### 7. BaseAudioAnalyzer Contract & Benchmark Verification
* Any modification or replacement of beat tracking algorithms must subclass `music/BaseAudioAnalyzer.py`.
* Before merging a change to the beat or tempo code, run the synthetic suite of the older benchmark (`python -m research.benchmarks.run_benchmark --suite synthetic --save-run`): it is the safety net kept by AXIOM-08 (section 4, "The old way"). It is no longer how a signal is improved or measured: that is the music lab ([`vialactee-researcher`](../vialactee-researcher/SKILL.md)), and the current measure of every signal is `research/scoreboard/SCOREBOARD.md`. Beat scores quoted from the older benchmark and its leaderboard are history.
* **Size limit:** `music/MultiBandOnsetAudioAnalyzer.py` is at its limit (621 lines, the AXIOM-07 ratchet in `tests/governance/test_axiom_07_code_governance.py`): it may shrink, never grow. New per-tick logic goes in a helper file of `music/` under 500 lines that the analyzer calls once per tick, as `music/BandKickSignals.py` does.
* Enforce the physical refractory lockout ($T_{\min} = \max(0.18\text{s}, 0.40 \times 60/\text{BPM})$) and backward wrap clamp on soft-snapping to prevent double-trigger chatter and phase jitter.

### 8. Musical Context Engine & Unified 3-Tier Visual Conductor
* High-level musical context is orchestrated by `music/MusicalContextEngine.py` and exposed via `self.listener.context`.
* It consumes speaker-aligned `rhythm_salience`, `beat_trust`, spectral power, 16-band Mel FFT, novelty, lookahead gradients ($\Delta R, \Delta P$), and boundary flags (`live_is_song_change`).
* Operates across 3 unified abstraction tiers:
  - **Tier 1 (Continuous Dynamic Kinetics):** `energy`, `tension`, `drop_progress` (smoothly sustained and decaying from 1.0 to 0.0 across the 1.5s `DROP_IMPACT` dwell), `spectral_tilt`, `vertical_center`.
  - **Tier 2 (4 Macro Scenes):** `CHILL`, `GROOVE`, `BUILDUP`, `DROP_IMPACT` governed by Schmitt hysteresis and dwell locks.
  - **Tier 3 (Micro Physical Badges):** `is_locked`, `is_syncopated`, `is_real_beat`, `is_silent`, `is_drop_impact` (1-frame arrival pulse), `is_drop_imminent`, `is_structural_cut`.
* Protects against premature drop arrivals during buildup risers (requires `drop_countdown <= 0.40s` or a post-silence transient) and false lookahead buildups across track boundaries (`live_is_song_change`).
* The legacy regime aliases (`current_regime`, `regime_blend`, etc.) were removed; use `scene`, `previous_scene`, `scene_blend`, `scene_dwell_time` and the `is_structural_cut` badge.

### 9. The Signal Record `listener.signals` (Truth-Mirrored, 36 Slots)
* `listener.signals` is a `MusicSignals` record (`music/MusicSignals.py`, `FIELDS`): one slot per value of the source of truth (`research/truth/`), each at speaker time. The list with meanings is [`config/music_signals.json`](../../../config/music_signals.json); the contract is section 6 of [`music_analyzer_contract.md`](../../../docs/contracts/music_analyzer_contract.md). A slot is `None` until something produces it.
* **6 slots are copied** by `Listener._bridge_signals` from older signals (`MusicSignals.BRIDGED`): `beat`, `bpm`, `drop`, `section_change`, `buildup`, `silence`.
* **`bpm` is the analyzer's `effective_bpm`.** In `MultiBandOnsetAudioAnalyzer` it is `bpm`, or half of it when [`music/TempoOctaveJudge.py`](../../../music/TempoOctaveJudge.py) decides so right after each tempo sweep (`bpm` $\ge 140$ and the judge's score at half tempo above $0.55\times$ its score at `bpm`; promoted 2026-12-04, work list M08). It changes only the reported number: `self.bpm`, the phase, the flywheel and the beats are untouched. The owner prefers the lowest plausible tempo; the beats are what matter. `DyadicMetricalAudioAnalyzer` keeps its own `effective_bpm` (sub-pulse).
* **The beats played are planned, not ticked** (since 2026-12-04, work list M18): in `MultiBandOnsetAudioAnalyzer` [`music/BeatPlanner.py`](../../../music/BeatPlanner.py) runs right after the flywheel (`self._beats.play(...)` in `detect_band_peaks`) and sets `is_beat`, `is_real_beat`, `is_dropped_beat`, `current_beat_tag` and `beat_count`; `beat_phase` comes from it. The beats are placed on the summed band rises by dynamic programming with the flywheel's tempo (or a clearly more regular period), committed 3 s after they are heard, fired at speaker time. Since 2026-12-09 (M20) it reads the tempo judge's `half` (`self._octave`): where that holds over most of the last 15 s and the beats run at 140 BPM or more, only every other beat is queued, the half with more high-band times low-band rise (bands 20-31 and 0-3: hats and kick, M29). The flywheel still runs and gives the tempo; its own beat count is `_fly_count` (its lock test). `DyadicMetricalAudioAnalyzer` sets `PLANNED_BEATS = False` and plays its flywheel's beats and half-beats.
* **14 slots are written by the analyzer** (`MusicSignals.PRODUCED`): `no_beat`, `kick`, `kick_present`, `band_bass`, `band_mid`, `band_high` (code in `music/BandKickSignals.py`; its delay line releases the entry closest to look-ahead old, not "at least" look-ahead old, which clock rounding made one tick late until 2026-12-10: do the same in any new delay line; `no_beat` reads the attack share of the lowest bands from `music/LowAttackShare.py`) `brightness` (code in `music/BrightnessSignal.py`), `loudness` (code in `music/LoudnessSignal.py`) `fullness` (code in `music/FullnessSignal.py`), `kick_level` (code in `music/KickLevelSignal.py`, which reads the confirmed kicks through `BandKickSignals.kick_count` / `kick_time`), `beat_strength` (code in `music/BeatStrengthSignal.py`, which reads the analyzer's band rises `dE`), `band_sub` (code in `music/SubLevelSignal.py`, from `ingestion.sub_mean_square`), `drums_level` (code in `music/DrumsLevelSignal.py`, from the rises of `multiband_fft_values`) and `bar_position` (code in `music/BarPositionSignal.py`, which counts the beats played `is_beat` in fours, or in eights while `effective_bpm` is 0.4 to 0.6 of their rate, and reads `dE`, the band levels, the 12 notes `ingestion.chroma_values`, and the phase and tempo of the planned beats, `BeatPlanner.phase_and_bpm`). All are called once per tick by `MultiBandOnsetAudioAnalyzer.detect_band_peaks` (`self._band_kick.update_from(...)`, `self._brightness.update(...)`, `self._loudness.update(...)`, `self._sub_level.update(...)`, `self._drums_level.update(...)`, `self._fullness.update(...)`, `self._kick_level.update_from(...)`, `self._beat_strength.update(...)`, `self._bar_position.update_from(...)`), so `DyadicMetricalAudioAnalyzer`, built on it, writes them too. They stay `None` for the first look-ahead seconds (5 s), and `brightness` also while nothing sounds. The legacy `AudioAnalyzer` does not write them.
* **`claimed_slots`:** a research analyzer that wants to write a copied slot itself names it in its class attribute `claimed_slots` (`music/BaseAudioAnalyzer.py`); `Listener` then leaves that slot alone. No production model claims a slot.
* The list of slots lives in four places kept identical by tests (`MusicSignals.FIELDS`, `config/music_signals.json`, section 6 of the contract, the truth files): `tests/governance/test_music_signals_contract.py`. Promoting a new slot is the supervisor's work, see [`vialactee-research-manager`](../vialactee-research-manager/SKILL.md) section 5.


