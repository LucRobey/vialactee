# Music Analyzer & DSP Sector Contract (`music_analyzer_contract.md`)

Sibling of [`mood_contract.md`](mood_contract.md) and [`transition_contract.md`](transition_contract.md). The music analysis and DSP sector lives in [`music/`](../../music/) and is a **sealed room**: production code outside `music/` reaches it only through [`music/api.py`](../../music/api.py).

---

## Part A: The Doors (authoritative)

**Wall rules** (enforced by [`tests/governance/test_music_isolation.py`](../../tests/governance/test_music_isolation.py) and [`tests/governance/test_docs_parity.py`](../../tests/governance/test_docs_parity.py))
1. Nothing in `music/` imports project code outside `music/` (`core/`, `modes/`, `connectors/`, `hardware/`, `transitions/`, `mood/`, ...). Only the Python standard library, `numpy`, and `music/` itself.
2. Production code outside `music/` imports **only** `music.api`. (Tests, `research/`, and developer studios in `tools/` / `scripts/` may import internal modules directly for benchmarking and diagnostics.)
3. None of the 10 music modules that were moved out of `core/` (`AudioIngestion.py`, `BaseAudioAnalyzer.py`, `AudioAnalyzer.py`, `MultiBandOnsetAudioAnalyzer.py`, `DyadicMetricalAudioAnalyzer.py`, `comb_kernels.py`, `StructuralNoveltyDetector.py`, `RhythmConfig.py`, `MusicalContextEngine.py`, `Listener.py`) may exist as shims in `core/`. The newer modules of `music/` (`MusicSignals.py`, the `*Signal.py` files and the others written there) are not in the list this test checks.
4. Every public attribute on `Listener` and `listener.context` (`MusicalContextEngine`) is documented in §2 and §3 below (`TestDocsParity.test_music_contract_parity`). **This file is the only place that states our trust (🟢 HIGH / 🟡 MEDIUM / 🟠 LOW) in each of these signals.** Trust is engineering guidance for people and agents writing or reviewing consumers; it is not encoded in Python and not enforced by a test. To change a signal's trust, edit its table row here and nowhere else.
5. The truth-mirrored signal record `listener.signals` (§6) has exactly the slots listed in [`config/music_signals.json`](../../config/music_signals.json), each documented in §6 and each tied to a value of the source of truth in `research/truth/` (`tests/governance/test_music_signals_contract.py`, `research/tests/test_truth_contract_parity.py`).

### Doors Across the Wall

| # | Door | Dir | Trust | Shape (in `music/api.py`) | Notes |
| :-: | :--- | :-: | :-: | :--- | :--- |
| 1 | Construction | in | ⚙️ CONFIG | `Listener(infos, analyzer_class=None)` | Reads `useMicrophone`, `fakeDelay` (`0.0 s`, live sound; `5.0 s` as an option), `analyzer_model`, `luminosity`, `sensibility`, `led_latency`, `audio_output_latency`, and `musical_context`. |
| 2 | PCM Audio Stream | in | 🟢 Physical | `listener.process_raw_audio(audio_data)` | Accepts a 4096-sample `float64`/`float32` PCM chunk (`44.1 kHz`) and updates 16-band Mel, 32-band Mel, and 12-bin chroma arrays in place. |
| 3 | Driving Clock & Reset | in | ⚙️ Lifecycle | `listener.update(fixed_dt=None)`, `listener.reset()`, `listener.begin_display_frame()` | `update` ticks ingestion envelopes, rhythm analyzer, delay ring buffer, and `listener.context`; it is called by the audio connector, 60 times per second of music. `begin_display_frame` is called by the display loop once per frame (§1.1). |
| 4 | Runtime Gain & Latency | in/out | ⚙️ CONFIG / 🟢 HIGH | `listener.luminosite`, `listener.sensi`, `listener.dynamic_audio_latency` | Live UI brightness/sensitivity sliders and PortAudio latency calibration setter. |
| 5 | `Listener` Signals | out | 🟢 / 🟡 / 🟠 / ⚙️ | `ListenerProtocol` (43 `@property` attributes) | Speaker-aligned ($T_{\text{speaker}}$) and lookahead ($T_{\text{lookahead}}$) signals (§2). |
| 6 | `MusicalContextEngine` | out | 🟢 / 🟡 / 🟠 | `listener.context` (`MusicalContextProtocol`, 31 `@property` attributes) | Unified 3-tier kinetics, macro scenes, and micro badges (§3). |
| 7 | Truth-Mirrored Signal Record | out | ⚪ unrated | `listener.signals` (`MusicSignals`, 37 slots) | One slot per value of the source of truth, at $T_{\text{speaker}}$; empty slots are `None` (§6). Not part of `ListenerProtocol`. A mode may read it knowingly (§6.1 rule 6). |

### Exported Symbols in `music/api.py`

| Symbol | Kind | Role |
| :--- | :--- | :--- |
| `Listener` | Class | Primary facade & zero-allocation circular delay ring buffer synchronizing `AudioIngestion`, `BaseAudioAnalyzer`, and `MusicalContextEngine` at speaker time ($T_{\text{speaker}}$). |
| `MusicalContextEngine` | Class | Unified 3-tier visual conductor exposed at `listener.context` (also used via `isinstance(ctx, MusicalContextEngine)`). |
| `MusicSignals` | Class | The truth-mirrored signal record exposed at `listener.signals` and written by analyzers through `analyzer.signals` (§6). |
| `MusicalScene` | `str, Enum` | 4 canonical macro scenes: `CHILL`, `GROOVE`, `BUILDUP`, `DROP_IMPACT`. |
| `ANALYZER_REGISTRY` | `Dict[str, Type]` | Maps `"DyadicMetricalAudioAnalyzer"`, `"MultiBandOnsetAudioAnalyzer"`, and `"AudioAnalyzer"` to their classes. |
| `DEFAULT_ANALYZER_MODEL` | `str` | `"MultiBandOnsetAudioAnalyzer"` (main analyzer since 2026-11-27, owner's decision; `"DyadicMetricalAudioAnalyzer"`, the same model plus the half-beat sub-pulse, was the default before and stays selectable). |
| `resolve_analyzer_class(spec)` | Function | Resolves a model name or class to a `BaseAudioAnalyzer` subclass; warns and falls back to default on unknown names. |
| `ListenerProtocol`, `MusicalContextProtocol` | `typing.Protocol` | Static type protocols documenting the consumer-facing surface injected into `modes/` and `core/TransitionBridge.py`. |

---

## 1. Dual Time-Horizon Invariant: $T_{\text{speaker}}$ vs $T_{\text{lookahead}}$

**The default is live sound (`fakeDelay = 0.0`, presets `mic` and `live_*`): there is no look-ahead and both horizons are the same instant.** Beats are guessed ahead (`music/LiveBeatPlanner.py`, [`rhythm_engine.md`](../architecture/rhythm_engine.md) §2.D3), and `Listener.tap_beat(at=None)` / `Listener.auto_beat()` let someone tap the beat or go back to the guessed one. `BUILDUP`, `DROP_IMPACT`, `drop_countdown` and the slots `drop` and `buildup` need the look-ahead and stay silent; the gradients stay at 0. Every new signal, mode and transition must work this way.

As an option (`fakeDelay = 5.0 s`, presets `spotify`, `spotify_aux`, `aux`) the analyzer hears 5.0 seconds ahead of the speakers, and `Listener` maintains **two distinct time horizons**:

```
Audio Stream (T_lookahead = t) ──► AudioIngestion + Rhythm Analyzer (live_*)
                                           │
                          Pre-allocated Circular Ring Buffer (5.0 s)
                                           │
                                           ▼
Speaker Output (T_speaker = t - 5.0s) ──► Listener delayed properties + MusicalContextEngine
```

1. **Speaker-Aligned Properties ($T_{\text{speaker}}$, no prefix):**
   * Synchronized with the physical sound waves leaving the speakers (`current_time - lookahead_seconds`).
   * **Visual modes (`modes/`) must only consume $T_{\text{speaker}}$ signals** so light impacts land within $< 50\text{ ms}$ of the audible transient (AXIOM-05).
2. **Lookahead Properties ($T_{\text{lookahead}}$, `live_*` prefix & gradients):**
   * Reflect the audio stream 5.0 seconds *ahead* of the speakers (`live_asserved_total_power`, `live_rhythm_salience`, `live_beat_trust`, `live_asserved_novelty`, `live_combined_novelty`, `live_is_song_change`, `live_is_verse_chorus_change`, plus `salience_gradient` $\Delta R$ and `power_gradient` $\Delta P$).
   * Consumed internally by `MusicalContextEngine` (to compute `BUILDUP` ramps and `drop_countdown`) and by `transitions/` (to pre-schedule transitions before a song boundary or drop reaches the speakers).

### 1.1 One-Frame Signals and the Display Loop

The analyzer ticks 60 times per second of music; the display loop ([`core/Mode_master.py`](../../core/Mode_master.py)) draws 30 times a second. A signal that is true for one tick and cleared on the next would be missed by the display about half the time. So:

* The one-frame signals are `is_beat`, `is_real_beat`, `is_dropped_beat`, `is_song_change`, `is_verse_chorus_change`, `live_is_song_change`, `live_is_verse_chorus_change` on `Listener`; `is_real_beat` and `is_drop_impact` on `listener.context`; and the event slots of `listener.signals` (§6).
* After every tick the `Listener` remembers which of them fired. `begin_display_frame()`, called once per display frame before the modes draw, makes everything that fired since the previous frame visible for that frame, then starts again. **Each event is seen for exactly one display frame.**
* Until `begin_display_frame()` has been called once, these properties show the value of the current tick. Benchmarks, studios and tests that read after every tick are therefore unchanged.
* Inside `music/`, per-tick logic reads the tick value (`Listener._tick`), never the held one.
* Consequence for modes: a one-frame signal can be up to one display frame (33 ms) late. Effects that must be tight should follow the continuous `beat_phase`; one-frame signals are for triggers.

Enforced by `tests/test_listener_display_hold.py`.

---

## 2. `Listener` Public Contract (43 Properties + 13 Internal Attributes)

### 2.1 🟢 HIGH Trust (11 Physical / Spectral Signals)

Direct spectral measurements, ADSR-normalized envelopes, and hardware calibration values. Safe for modes to consume directly every frame without confidence gating.

| Signal | Type & Shape | Range / Units | Time Horizon | Description |
| :--- | :--- | :--- | :-: | :--- |
| `fft_band_values` | `np.ndarray (16,) float64` | $\ge 0.0$ | $T_{\text{speaker}}$ | Raw 16-band Mel filterbank magnitudes. |
| `smoothed_fft_band_values` | `np.ndarray (16,) float64` | $\ge 0.0$ | $T_{\text{speaker}}$ | ADSR-smoothed (fast attack, slow release) 16-band Mel magnitudes. |
| `asserved_fft_band` | `np.ndarray (16,) float64` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | ADSR-normalized (local/global max) 16-band Mel spectrum; primary per-band drive for visual modes. |
| `band_proportion` | `np.ndarray (16,) float64` | $[0.0, 1.0]$, $\sum \le 1$ | $T_{\text{speaker}}$ | Relative energy share of each of the 16 Mel bands. |
| `band_means` | `np.ndarray (16,) float64` | $\ge 0.0$ | $T_{\text{speaker}}$ | Rolling mean energy per Mel band. |
| `band_flux` | `np.ndarray (16,) float64` | $\ge 0.0$ | $T_{\text{speaker}}$ | Half-wave rectified spectral onset flux $\max(0, E_b[t] - E_b[t-1])$ across the 16 Mel bands. |
| `smoothed_total_power` | `float` | $\ge 0.0$ | $T_{\text{speaker}}$ | Exponentially smoothed total acoustic power. |
| `asserved_total_power` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | ADSR-normalized total acoustic power at speaker time. |
| `live_asserved_total_power` | `float` | $[0.0, 1.0]$ | $T_{\text{lookahead}}$ | ADSR-normalized total acoustic power at the live lookahead horizon. |
| `dynamic_audio_latency` | `float` | seconds ($\ge 0.0$) | Hardware | Dynamic PortAudio capture-to-Hanning-window-center latency calibration. |
| `sound_heard` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Is there any music at all, on a fixed scale (`music/SoundPresence.py`). `False` after 1.5 s of silence, of a steady hum, or without sound card; `True` again after 0.3 s of sound. While it is about to be `False` (0.5 s of quiet) no beat is played. Brings the calm look (`core/CalmLook.py`); modes have no reason to read it. |

### 2.2 🟡 MEDIUM Trust (15 Tempo, Phase & Confidence Signals)

Probabilistic estimates from the Anticipation Flywheel. **Guidance:** Consumers reading `beat_phase`, `is_beat`, `bpm`, `is_real_beat`, or `beat_count` should gate or blend by a confidence signal (`rhythm_lock`, `beat_trust`, `rhythm_salience`, `is_locked`, `beat_confidence`, or `Mode.beat_pulse()`) and stay smoothly animated when confidence is `0.0`.

| Signal | Type | Range / Values | Time Horizon | Description |
| :--- | :--- | :--- | :-: | :--- |
| `bpm` | `float` | $[60.0, \sim 260.0]$ | $T_{\text{speaker}}$ | Effective metrical tempo in BPM (`effective_bpm` when sub-pulses are active, else nominal tactus). Only `DyadicMetricalAudioAnalyzer` has sub-pulses; the main analyzer (`MultiBandOnsetAudioAnalyzer`) reports the tactus, 60 to 200, or half of it (`effective_bpm`, `music/TempoOctaveJudge.py`) when it is 140 or more and half fits the onsets nearly as well; then two beats fall in each reported beat. |
| `beat_phase` | `float` | $[0.0, 1.0)$ | $T_{\text{speaker}}$ | Continuous sawtooth metrical beat phase ($0.0$ = beat strike). |
| `beat_count` | `int` | $\ge 0$ | $T_{\text{speaker}}$ | Cumulative metrical beat counter since startup/reset. |
| `is_beat` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | 1-frame impulse true on the frame `beat_phase` wraps across `0.0`. |
| `is_real_beat` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | 1-frame beat tick validated by physical acoustic transient energy. |
| `is_dropped_beat` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | 1-frame beat tick where the flywheel coasted without a physical transient. |
| `beat_tag` | `str` | `"Bass/Kick"`, `"Snare/Mid"`, `"Hi-hat/Cymbal"` | $T_{\text{speaker}}$ | Dominant frequency-band instrument classification for the most recent beat at $T_{\text{speaker}}$. |
| `beat_confidence` | `float` | $[0.0, 1.0]$ | $T_{\text{lookahead}}$ | Raw Pearson template correlation confidence score (`analyzer.confidence_score`). |
| `beat_trust` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Speaker-delayed beat tracking trust score. |
| `live_beat_trust` | `float` | $[0.0, 1.0]$ | $T_{\text{lookahead}}$ | Lookahead beat tracking trust score. |
| `rhythm_salience` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Speaker-delayed rhythmic salience (pulse clarity + crest factor + periodicity). |
| `live_rhythm_salience` | `float` | $[0.0, 1.0]$ | $T_{\text{lookahead}}$ | Lookahead rhythmic salience score. |
| `standalone_bpm` | `float` | $[60.0, \sim 260.0]$ | $T_{\text{speaker}}$ | Backward-compatibility alias for `bpm` (`effective_bpm` in both analyzers). |
| `standalone_phase` | `float` | $[0.0, 1.0)$ | $T_{\text{speaker}}$ | Backward-compatibility alias for `beat_phase`. |
| `flywheel_status` | `str` | `"locked"`, `"coasting"`, ... | $T_{\text{speaker}}$ | Diagnostic status label of the Anticipation Flywheel. |

### 2.3 🟠 LOW Trust (14 Heuristic Novelty, Boundary, Gradient & Uncalibrated Pitch Signals)

Structural boundary heuristics, lookahead-minus-speaker gradients, and uncalibrated chromagram pitch bins. Prone to false positives and broadband harmonic pollution. **Guidance:** Prefer not to drive visuals directly from `is_song_change`, `is_verse_chorus_change`, `chroma_values`, or `smoothed_chroma_values` in concrete modes (the chromagram is currently uncalibrated); boundary flags are meant for `transitions/` (behind cooldowns) and `MusicalContextEngine`.

| Signal | Type | Range / Values | Time Horizon | Description |
| :--- | :--- | :--- | :-: | :--- |
| `chroma_values` | `np.ndarray (12,) float64` | $\ge 0.0$ | $T_{\text{speaker}}$ | Raw 12-pitch-class chromagram magnitudes (`C, C#, D, ..., B`); uncalibrated against broadband percussion/harmonics. |
| `smoothed_chroma_values` | `np.ndarray (12,) float64` | $\ge 0.0$ | $T_{\text{speaker}}$ | ADSR-smoothed 12-pitch-class chromagram magnitudes; uncalibrated against broadband percussion/harmonics. |
| `is_song_change` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Speaker-delayed song change boundary flag. |
| `is_verse_chorus_change` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Speaker-delayed structural section boundary flag. |
| `live_is_song_change` | `bool` | `True` / `False` | $T_{\text{lookahead}}$ | Lookahead song change boundary flag (5.0 s ahead of speakers with the look-ahead, at once with live sound). |
| `live_is_verse_chorus_change` | `bool` | `True` / `False` | $T_{\text{lookahead}}$ | Lookahead structural section boundary flag (5.0 s ahead of speakers with the look-ahead, at once with live sound). |
| `asserved_novelty` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Speaker-delayed ADSR-normalized structural novelty score. |
| `combined_novelty` | `float` | $\ge 0.0$ | $T_{\text{speaker}}$ | Speaker-delayed raw STM-vs-LTM Euclidean novelty score. |
| `live_asserved_novelty` | `float` | $[0.0, 1.0]$ | $T_{\text{lookahead}}$ | Lookahead ADSR-normalized structural novelty score. |
| `live_combined_novelty` | `float` | $\ge 0.0$ | $T_{\text{lookahead}}$ | Lookahead raw STM-vs-LTM structural novelty score. |
| `novelty_lm` | `float` | $\ge 0.0$ | $T_{\text{speaker}}$ | Speaker-delayed local-maximum envelope of structural novelty. |
| `novelty_gm` | `float` | $\ge 0.0$ | $T_{\text{speaker}}$ | Speaker-delayed global-maximum envelope of structural novelty. |
| `salience_gradient` | `float` | $[-1.0, 1.0]$ | $\Delta(T_{\text{lookahead}}, T_{\text{speaker}})$ | Forward rhythmic salience gradient $\Delta R = R_{\text{live}} - R_{\text{speaker}}$ (delegated to `context.salience_gradient`). |
| `power_gradient` | `float` | $[-1.0, 1.0]$ | $\Delta(T_{\text{lookahead}}, T_{\text{speaker}})$ | Forward acoustic power gradient $\Delta P = P_{\text{live}} - P_{\text{speaker}}$ (delegated to `context.power_gradient`). |

### 2.4 ⚙️ CONFIG (3 Configuration Properties)

User-configurable runtime settings and static filterbank dimensions proxied from `AudioIngestion`.

| Property | Type | Range / Default | Description |
| :--- | :--- | :--- | :--- |
| `luminosite` | `float` | $[0.0, 1.0]$ (default `1.0`) | Master chandelier brightness scalar controlled from the Live Deck UI. |
| `sensi` | `float` | $> 0.0$ (default `1.0`) | Global audio input sensitivity multiplier controlled from the Live Deck UI. |
| `nb_of_fft_band` | `int` | `16` | Number of coarse Mel frequency bands exposed to visual modes. |

### 2.5 `Listener` Internal Attributes (13 Non-Signals)

Orchestrator lifecycle methods and internal component references (not visual signals):

| Attribute | Kind | Purpose |
| :--- | :--- | :--- |
| `analyzer` | `BaseAudioAnalyzer` | Active rhythm analyzer instance (used by simulator HUD and tests). |
| `context` | `MusicalContextEngine` | Unified 3-tier musical context engine (§3). |
| `ingestion` | `AudioIngestion` | Vectorized DSP front-end instance. |
| `signals` | `MusicSignals` | Truth-mirrored signal record (§6): the same object as `analyzer.signals` until the display loop has called `begin_display_frame()` once, then the copy held for the display frame (§1.1). |
| `reset` | Method (`reset()`) | Resets ingestion, analyzer, ring buffers, and `context` on track change. |
| `update` | Method (`update()`) | Advances one 1/60 s tick of ingestion, analyzer, ring buffer, and `context`. Called by the audio connector, for an audio file and for live sound alike; the connector then sets `listener.is_externally_clocked = True` (an attribute the connector puts on the listener, not one `Listener` defines) so that the display loop does not call it too. The display loop calls it only when no audio connector clocks the listener. |
| `begin_display_frame` | Method (`begin_display_frame()`) | Called by the display loop once per frame: shows the one-frame signals that fired since the previous frame (§1.1). |
| `frame_dt` | `Optional[float]` | Seconds of music between the last two calls of `begin_display_frame()`, 1/30 in the installation; `None` before the first call. `dt` is one analyzer tick, half of it there. A mode gets it as `self.dt` with `FRAME_DT = True`. |
| `sound` | `SoundPresence` | Decides `sound_heard`, and takes back the beats that fall in a silence. |
| `audio_lost` | `bool` | Set by the audio connector while the sound card gives nothing: the analyzer is then fed silence, and `sound_heard` does not wait for the look-ahead. |
| `on_tick` | Callable or `None` | Called after each tick with (beat now, seconds until a light for the next beat must leave or `None`, `sound_heard`). Used by `connectors/Midi_beat.py`. |
| `process_raw_audio` | Method (`process_raw_audio(audio_data)`) | Feeds a raw PCM audio chunk into `AudioIngestion`. |
| `tap_beat` | Method (`tap_beat(at=None)`) | One press of the Tap key at time `at` (`time.time()`). Returns the presses counted, whether the tapped beat is used and its tempo, or `None` when the sound is not live (§1). |
| `tap_status` | Method (`tap_status()`) | The same answer as `tap_beat`, without a press. |
| `auto_beat` | Method (`auto_beat()`) | Leaves the tapped beat for the guessed one; `False` when the sound is not live. |

---

## 3. `MusicalContextEngine` (`listener.context`) Contract (31 Signals + 19 Internal Attributes)

### 3.1 🟢 HIGH Trust (7 Physical & Kinetic Signals)

Continuous physical kinetics and Schmitt-stabilized acoustic power/silence states at $T_{\text{speaker}}$. Safe to drive visual modes directly every frame.

| Signal | Type | Range | Time Horizon | Description |
| :--- | :--- | :--- | :-: | :--- |
| `energy` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Composite continuous visual energy drive ($\text{clamp}(0.50 \cdot P + 0.30 \cdot S + 0.20 \cdot (S \cdot T), 0.0, 1.0)$). |
| `power` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Speaker-aligned `asserved_total_power`. |
| `live_power` | `float` | $[0.0, 1.0]$ | $T_{\text{lookahead}}$ | Lookahead `live_asserved_total_power`. |
| `spectral_tilt` | `float` | $[-1.0, 1.0]$ | $T_{\text{speaker}}$ | High-frequency vs low-frequency balance across the 16 Mel bands ($-1$ = bass-heavy, $+1$ = treble-heavy). |
| `vertical_center` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Normalized spectral center of mass across the 16 Mel bands. |
| `is_power_high` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Schmitt-triggered high acoustic power state (`power_low = 0.35`, `power_high = 0.50`). |
| `is_silent` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Schmitt-triggered acoustic silence guard (`silence_threshold = 0.05`, `silence_exit_threshold = 0.08`). |

### 3.2 🟡 MEDIUM Trust (6 Rhythm Confidence Signals & Badges)

Confidence scores and Schmitt-gated micro badges derived from the rhythm flywheel.

| Signal | Type | Range / Values | Time Horizon | Description |
| :--- | :--- | :--- | :-: | :--- |
| `salience` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Speaker-aligned rhythmic salience (`listener.rhythm_salience`). |
| `live_salience` | `float` | $[0.0, 1.0]$ | $T_{\text{lookahead}}$ | Lookahead rhythmic salience (`listener.live_rhythm_salience`). |
| `beat_trust` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Speaker-aligned beat tracking trust (`listener.beat_trust`). |
| `is_locked` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Schmitt-triggered beat trust lock (`_is_trust_high`, entering at `beat_trust >= 0.50`, exiting at `< 0.35`). |
| `is_real_beat` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Speaker-time beat tick verified by acoustic power (`listener.is_beat and power >= 0.20`). |
| `is_syncopated` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | High rhythmic salience while 4/4 flywheel trust is low (`_is_salience_high and beat_trust < trust_low`). |

### 3.3 🟠 LOW Trust (18 Scene, Drop & Structural Heuristics)

Macro scene states, lookahead drop predictors, and structural boundary badges. **Guidance:** Concrete modes (`modes/*_mode.py`) should not read `scene`, `is_drop_impact`, `is_drop_imminent`, or `is_structural_cut` directly. Instead, `mood/` smooths `scene` into 🟢 `mood_modifiers`, and `Mode.py` provides the gated `self.drop_hit` and `self.drop_decay` helpers.

| Signal | Type | Range / Values | Time Horizon | Description |
| :--- | :--- | :--- | :-: | :--- |
| `scene` | `MusicalScene` | `CHILL`, `GROOVE`, `BUILDUP`, `DROP_IMPACT` | $T_{\text{speaker}}$ | Active macro musical scene governed by Schmitt hysteresis and dwell locks. |
| `previous_scene` | `MusicalScene` | `CHILL`, `GROOVE`, `BUILDUP`, `DROP_IMPACT` | $T_{\text{speaker}}$ | Previous macro musical scene prior to the latest scene transition. |
| `scene_blend` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Linear blend progress from `previous_scene` to `scene` over `transition_time`. |
| `scene_dwell_time` | `float` | seconds ($\ge 0.0$) | $T_{\text{speaker}}$ | Time elapsed in the current `scene`. |
| `is_ambient` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Scene helper (`scene == MusicalScene.CHILL`). |
| `is_rhythmic` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Scene helper (`scene in (MusicalScene.GROOVE, MusicalScene.DROP_IMPACT)`). |
| `is_in_pocket` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Scene + lock helper (`scene == MusicalScene.GROOVE and is_locked`). |
| `is_buildup` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Scene helper (`scene == MusicalScene.BUILDUP`). |
| `drop_countdown` | `float` | seconds ($[-2.0, 5.0]$) | $T_{\text{lookahead}} \to T_{\text{speaker}}$ | Estimated seconds remaining until the predicted drop reaches the speakers. |
| `drop_progress` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Ramps $0 \to 1$ across `BUILDUP` and decays $1 \to 0$ across the 1.5 s `DROP_IMPACT` dwell. |
| `pre_drop_cooldown` | `float` | seconds ($\ge 0.0$) | $T_{\text{speaker}}$ | Cooldown timer preventing repeated back-to-back `BUILDUP` detections. |
| `is_drop_imminent` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | True during `BUILDUP` when `drop_countdown <= 0.40 s`. |
| `is_drop_impact` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | 1-frame arrival pulse on the frame `scene` transitions into `DROP_IMPACT`. |
| `is_structural_cut` | `bool` | `True` / `False` | $T_{\text{speaker}}$ | Sustained for `structural_dwell_time` (`1.2 s`) after a song or verse/chorus boundary at $T_{\text{speaker}}$. |
| `novelty` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Clamped speaker-aligned `asserved_novelty`. |
| `tension` | `float` | $[0.0, 1.0]$ | $T_{\text{speaker}}$ | Macro tension curve combining `drop_progress`, `novelty`, and positive lookahead gradients. |
| `salience_gradient` | `float` | $[-1.0, 1.0]$ | $\Delta(T_{\text{lookahead}}, T_{\text{speaker}})$ | Clamped forward salience delta $\Delta R = \text{live\_salience} - \text{salience}$. |
| `power_gradient` | `float` | $[-1.0, 1.0]$ | $\Delta(T_{\text{lookahead}}, T_{\text{speaker}})$ | Clamped forward power delta $\Delta P = \text{live\_power} - \text{power}$. |

### 3.4 `MusicalContextEngine` Internal Attributes (19 Non-Signals)

Lifecycle methods, parent back-reference, and Schmitt / dwell configuration constants:

| Attribute | Kind | Default / Purpose |
| :--- | :--- | :--- |
| `listener` | `Listener` | Back-reference to the owning `Listener` facade. |
| `reset` | Method (`reset()`) | Resets all scene, Schmitt, and countdown states. |
| `update` | Method (`update(dt)`) | Advances scene evaluation, Schmitt triggers, and modulation envelopes by `dt` seconds. |
| `get_state_snapshot` | Method (`get_state_snapshot()`) | Returns a JSON-serializable dict for studio/telemetry inspection (not hot-path). |
| `salience_high`, `salience_low` | `float` | `0.45`, `0.35` — Schmitt hysteresis thresholds for rhythmic salience. |
| `trust_high`, `trust_low` | `float` | `0.50`, `0.35` — Schmitt hysteresis thresholds for beat trust. |
| `power_high`, `power_low` | `float` | `0.50`, `0.35` — Schmitt hysteresis thresholds for total power. |
| `silence_threshold`, `silence_exit_threshold` | `float` | `0.05`, `0.08` — Schmitt hysteresis thresholds for `is_silent`. |
| `drop_buildup_threshold` | `float` | `0.40` — Forward salience gradient threshold ($\Delta R$) for `BUILDUP`. |
| `drop_buildup_power_threshold` | `float` | `0.40` — Forward power gradient threshold ($\Delta P$) for `BUILDUP`. |
| `min_dwell_time` | `float` | `1.0 s` — Minimum scene dwell time before a non-drop transition is allowed. |
| `transition_time` | `float` | `0.5 s` — Duration over which `scene_blend` ramps from `0.0` to `1.0`. |
| `structural_dwell_time` | `float` | `1.2 s` — Duration `is_structural_cut` stays active after a boundary. |
| `pre_drop_cooldown_time` | `float` | `16.0 s` — Minimum cooldown between consecutive `BUILDUP` detections. |
| `drop_impact_dwell_time` | `float` | `1.5 s` — Duration of the `DROP_IMPACT` scene dwell before returning to `GROOVE`. |

---

## 4. `BaseAudioAnalyzer` Subclass Contract & 4-Step Lifecycle

Every rhythm and structural analyzer in `music/` and `research/` subclasses [`music/BaseAudioAnalyzer.py`](../../music/BaseAudioAnalyzer.py) (verified by `tests/test_analyzer_contract_compliance.py`):

1. **Step 1 — Multi-Band ODF Ingestion (`_ingest_multiband_derivative_odf`):** Computes half-wave rectified onset derivatives across the 32 Mel bands (`ingestion.multiband_fft_values`), separates instrument streams ($y_{\text{kick}}, y_{\text{snare}}, y_{\text{hat}}, y_{\text{mid}}$), and appends to the 5.0 s circular ODF ring buffer.
2. **Step 2 — Periodic Tempo & Phase Sweep (`_run_tempo_and_phase_sweep`):** Evaluates the dense Pearson pulse template bank (`music/comb_kernels.py`), performs kick-conditioned anti-phase disambiguation ($K_{\text{anti}} > 1.25 \cdot K_1$), and updates `bpm`, `confidence_score`, `live_rhythm_salience`, and `live_beat_trust`. Right after each sweep, [`music/TempoOctaveJudge.py`](../../music/TempoOctaveJudge.py) decides whether the reported tempo `effective_bpm` is `bpm` or half of it (half when `bpm` $\ge 140$ and the judge's score at half tempo is above $0.55\times$ its score at `bpm`); `bpm` itself, the phase and the beats are not changed.
3. **Step 3 — Speaker Back-Projection & Continuous Flywheel (`_advance_speaker_flywheel`):** Back-projects lookahead phase $\phi_{\text{ingest}}$ to $T_{\text{speaker}}$ accounting for `lookahead_seconds`, `dynamic_audio_latency`, and `hardware_latency = led_latency - audio_output_latency`. Advances `speaker_phase`, soft-snaps with backward-wrap clamping, enforces the physical refractory lockout ($T_{\min} = \max(0.18\text{ s}, 0.40 \times 60/\text{BPM})$), and emits `is_beat`, `is_real_beat`, `is_dropped_beat`, `beat_count`, and `current_beat_tag` (`"Bass/Kick"`, `"Snare/Mid"`, `"Hi-hat/Cymbal"`).
4. **Step 4 — Structural Novelty & Telemetry (`update_structural_novelty` / `capture_frame_telemetry`):** Updates `StructuralNoveltyDetector` (`is_song_change`, `is_verse_chorus_change`, `asserved_novelty`, `combined_novelty`) and provides per-frame telemetry dicts for the offline benchmark harness.

---

## 5. Real-Time Performance & Safety Guarantees

* **AXIOM-01 (Frame Budget):** Full `Listener.update()` (ingestion + 32-band analyzer + novelty + ring buffer + context) executes in $\le 3.0\text{ ms}$ per 60 Hz tick on Raspberry Pi ARM Cortex-A72 (`< 0.50 ms` typical).
* **AXIOM-02 (Zero Heap Allocations):** All FFT windows, Mel matrices, ring buffers, and context states are pre-allocated in `__init__()`. `update()` mutates arrays in place with zero dynamic heap allocations.
* **AXIOM-05 (Lookahead Sync):** All unprefixed properties on `Listener` and `MusicalContextEngine` are delayed by `lookahead_seconds` so visual events align with speaker output within $< 50\text{ ms}$.
* **AXIOM-07 (Code Governance):** Every file in `music/` obeys the 500-line cap (or the one-way ratchet in `test_axiom_07_code_governance.py`).

---

## 6. Truth-Mirrored Signal Record (`listener.signals`, 37 Slots)

The source of truth (`research/truth/`, one file per track, built offline) says what is in a song and when. `listener.signals` is its live mirror: **one slot per value of the truth, with the same meaning**, so that the analyzer can be graded against the truth slot by slot. The record is the class `MusicSignals` in [`music/MusicSignals.py`](../../music/MusicSignals.py); the machine-readable list of slots is [`config/music_signals.json`](../../config/music_signals.json).

### 6.1 Rules

1. **Speaker time.** Every slot describes what is being heard right now ($T_{\text{speaker}}$). The analyzer hears the music `lookahead_seconds` earlier and may use that future to decide. A measured value is written on the tick closest to `lookahead_seconds` after it was heard (for the band levels and `kick`, since 2026-12-10).
2. **Empty is `None`.** A slot that nothing produces holds `None`, which is falsy: a reader sees "no hit", "not present", "nothing". `None` never means "false"; it means "the analyzer does not know".
3. **Three kinds.** An *event* is true (or a strength above 0) on the single frame where the thing happens. A *state* holds for as long as the thing lasts. A *value* changes continuously.
4. **Who fills a slot.** `Listener` fills the 5 🔗 BRIDGED slots from signals the sector already produces (`MusicSignals.BRIDGED`). The main analyzer (`MultiBandOnsetAudioAnalyzer`, and `DyadicMetricalAudioAnalyzer` which is built on it) writes the 30 🟢 PRODUCED slots itself (`MusicSignals.PRODUCED`), each promoted from the music lab with the owner's approval: `no_beat`, `kick`, `kick_present`, `band_bass`, `band_mid`, `band_high` through [`music/BandKickSignals.py`](../../music/BandKickSignals.py) (2026-11-27; `kick` must die away since 2026-12-01; `no_beat` also where the low end has no drum attack, [`music/LowAttackShare.py`](../../music/LowAttackShare.py), since 2026-12-08), `brightness` through [`music/BrightnessSignal.py`](../../music/BrightnessSignal.py) (2026-11-29), `loudness` through [`music/LoudnessSignal.py`](../../music/LoudnessSignal.py) (2026-11-30), `fullness` through [`music/FullnessSignal.py`](../../music/FullnessSignal.py) (2026-11-30), `kick_level` through [`music/KickLevelSignal.py`](../../music/KickLevelSignal.py) (2026-12-02), `beat_strength` through [`music/BeatStrengthSignal.py`](../../music/BeatStrengthSignal.py) (2026-12-04; its truth comes from one drum separation, which the owner accepted; since 2026-12-22 it reads 0 from 12 dB under the song's loud hits, 20 dB before, so soft beats read lower), `band_sub` through [`music/SubLevelSignal.py`](../../music/SubLevelSignal.py) (2026-12-22; from `AudioIngestion.sub_mean_square`, the energy from 20 to 60 Hz), `drums_level` through [`music/DrumsLevelSignal.py`](../../music/DrumsLevelSignal.py) (2026-12-22; the sudden rises of the 32 bands), `breakdown` through [`music/BreakdownSignal.py`](../../music/BreakdownSignal.py) (2026-12-22; no steady kick for 4 s or more), `bass_level` through [`music/BassLevelSignal.py`](../../music/BassLevelSignal.py) (2026-12-22; the low notes that are held, from `AudioIngestion.bass_powers`, 54 to 162 Hz), `other_level` through [`music/OtherLevelSignal.py`](../../music/OtherLevelSignal.py) (2026-12-23), `vocal_present` through [`music/VocalPresentSignal.py`](../../music/VocalPresentSignal.py) (2026-12-23; two small networks with memory, on the 32 bands and on the 120 of `AudioIngestion.note_bands`, weights in `music/VocalPresentNet.npz` and `music/VocalPresentNotesNet.npz`; since 2026-12-29 the two networks of `music/FamilyEar.py` vote too), `drums_present` through [`music/DrumsPresentSignal.py`](../../music/DrumsPresentSignal.py) (2026-12-23; the kick keeps coming, the drums level is up and there is a beat), `snare` through [`music/SnareSignal.py`](../../music/SnareSignal.py) (2026-12-25; a small network on the 32 bands, weights in `music/SnareNet.npz`), `hat` through [`music/HatSignal.py`](../../music/HatSignal.py) (2026-12-27; read from the memory of the same network), `bass_present` through [`music/BassPresentSignal.py`](../../music/BassPresentSignal.py) (2026-12-27; the mean of `bass_level`, two limits), `chord` through [`music/ChordSignal.py`](../../music/ChordSignal.py) (2026-12-28; one small network used for each of the 12 roots), `vocal_level` through [`music/VocalLevelSignal.py`](../../music/VocalLevelSignal.py) (2026-12-28; since 2026-12-29 an answer of the small network of [`music/FamilyEar.py`](../../music/FamilyEar.py), which also gives `bass_present` a small push, averaged with the answer of a second one, strict about false voices), `other_present` and `layers` through [`music/LayersSignal.py`](../../music/LayersSignal.py) (2026-12-28; the mean of `other_level` over 1 s, and the count of the four `*_present`), `riser` through [`music/RiserSignal.py`](../../music/RiserSignal.py) (2026-12-28; a steady climb of the middle pitch above 300 Hz over 3.5 s), `beats_per_bar` through [`music/BeatsPerBarSignal.py`](../../music/BeatsPerBarSignal.py) (2026-12-28; how alike the beats are three and four apart), `section_change` through [`music/SectionChangeSignal.py`](../../music/SectionChangeSignal.py) (2026-12-30; the levels of the last 1.6 s against the 7 s before; until then a copy of `is_verse_chorus_change`, which the panel transitions still read), `style` through [`music/StyleSignal.py`](../../music/StyleSignal.py) (2027-01-01; a ready-made network of 400 styles, run on a side thread every 2 s), and `bar_position` through [`music/BarPositionSignal.py`](../../music/BarPositionSignal.py) (2026-12-04; it counts the analyzer's own beats in fours, or in eights where they run at double speed since 2026-12-05, hears a change of notes as beat 1 since 2026-12-09, keeps a memory of about 64 beats and no longer takes a bright kick for a snare since 2026-12-22, assumes four beats to the bar, and reads 0 between the music reaching the speakers and the first beat). They stay `None` until the first audio has reached the speakers (`lookahead_seconds` after the start or a reset), `brightness` is also `None` while nothing sounds, and the legacy `AudioAnalyzer` leaves them all empty. Any other slot is filled by a rhythm analyzer writing `self.signals.<name>` once per tick, with the value at speaker time. `BaseAudioAnalyzer` creates the record, so a model only writes the slots it works on, and `Listener` shares the same object (once the display loop runs, `listener.signals` returns the copy held for the display frame, §1.1). A research model that wants to replace a 🔗 BRIDGED slot names it in its class attribute `claimed_slots`; `Listener` then leaves that slot to the model. No production model claims a slot. The `beat` slot is bridged from `is_beat`, which in the main analyzer is played by [`music/BeatPlanner.py`](../../music/BeatPlanner.py) since 2026-12-04 (beats planned on the onsets with the look-ahead; `beat_phase` runs from 0 at a beat to 1 at the next planned one); `DyadicMetricalAudioAnalyzer` keeps its flywheel's beats.
5. **No allocation.** Writing a slot stores a reference (AXIOM-02). `as_dict()` allocates and is for studios, telemetry and the benchmark only.
6. **Not rated: a mode may read a slot, knowingly.** No slot has a trust level yet. A 🔗 BRIDGED slot is only as good as the signal it copies (see its row in §2 or §3); every filled slot is graded against the truth in `research/scoreboard/SCOREBOARD.md`, but a score is not a rating. By the owner's decision of 2026-11-28 a mode may read a slot the owner has not rated, on three conditions: (a) it gives a fallback for every slot it reads, because a slot can be `None`; (b) its file header names the slots it reads and says they are not rated by the owner (enforced by `tests/governance/test_music_signals_contract.py` for `modes/` and `research/choreography/candidates/`); (c) nothing is claimed about how the mode looks because of a score. `listener.signals` stays outside `ListenerProtocol`. When the owner rates a slot, the rating is written in this section and the header line may drop that slot.
7. **One list, four places.** The slots of `MusicSignals`, the entries of `config/music_signals.json`, the rows below, and the values of the truth files are kept identical by `tests/governance/test_music_signals_contract.py` and `research/tests/test_truth_contract_parity.py`. To add a signal, add it to the truth first.

### 6.2 Pulse

| Slot | Kind | Type & Range | Meaning | Truth it is graded against | Status |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `signals.beat` | event | `bool`, true / false | A main beat falls on this frame: the pulse a person would tap. | `beats.t`: found within 50 ms of a truth beat outside no-beat stretches: hits, misses, false alarms (F1) | 🔗 BRIDGED from `Listener.is_beat` (the main analyzer's planned beats, `music/BeatPlanner.py`, since 2026-12-04; since 2026-12-09 every other one, the half with the most hats, snares and kick together, where the tempo judge halves the tempo of beats at 140 BPM or more) |
| `signals.bpm` | value | `float`, 60 to 260 | Tempo in beats per minute, at the level a person would tap. Half and double count as wrong. | `beats.bpm`: share of the time within 4% of the truth tempo; half and double reported apart | 🔗 BRIDGED from `Listener.bpm` (the analyzer's `effective_bpm`: the lowest plausible tempo, so a fast tempo may be reported halved while the beats keep their rate) |
| `signals.no_beat` | state | `bool`, true / false | There is no pulse to follow right now: free intro, talking, a passage out of time. | `regions.no_beat`: share of the time correct; delay at each edge | 🟢 PRODUCED by `BandKickSignals.update` |
| `signals.bar_position` | state | `int`, 1 to beats_per_bar, 0 = unknown | Position in the bar of the latest beat. 1 is the first beat of the bar. Counts the analyzer's beats in fours (in eights, two per position, while `effective_bpm` is 0.4 to 0.6 of their rate). With live sound each beat is measured two beats late, and since 2027-01-01 where its drum is, whatever the delay of the lamps. | `beats.bar_pos`: share of the beats carrying the right number | 🟢 PRODUCED by `BarPositionSignal.update` |
| `signals.beats_per_bar` | value | `int`, 3 or 4 | Number of beats in a bar: 3 or 4, other counts are not looked for. | `meter.beats_per_bar`: share of the time equal to the truth | 🟢 PRODUCED by `BeatsPerBarSignal.update` |
| `signals.beat_strength` | state | `float`, 0 to 1 | How hard the drums hit around now: read at a beat, how hard the drums mark that beat. Not held between beats. | `beats.strength`: follows the truth value beat by beat (correlation); truth from one drum separation, accepted by the owner | 🟢 PRODUCED by `BeatStrengthSignal.update` |

### 6.3 Drums

| Slot | Kind | Type & Range | Meaning | Truth it is graded against | Status |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `signals.kick` | event | `float`, 0 to 1, 0 = no hit | A kick drum hit on this frame, with its strength. | `drums.pieces.kick`: found within 50 ms: hits, misses, false alarms (F1) | 🟢 PRODUCED by `BandKickSignals.update` (with live sound guessed ahead by `LiveKick`) |
| `signals.snare` | event | `float`, 0 to 1, 0 = no hit | A snare or clap hit on this frame, with its strength. | `drums.pieces.snare`: found within 50 ms: hits, misses, false alarms (F1) | 🟢 PRODUCED by `SnareSignal.update`; with live sound guessed ahead by `music/LiveSnare.py` (since 2027-01-01) |
| `signals.hat` | event | `float`, 0 to 1, 0 = no hit | A hi-hat hit on this frame, with its strength. | `drums.pieces.hat`: found within 50 ms: hits, misses, false alarms (F1) | 🟢 PRODUCED by `HatSignal.update` (83 ms late with live sound) |
| `signals.tom` | event | `float`, 0 to 1, 0 = no hit | A tom hit on this frame, with its strength. | `drums.pieces.tom`: found within 50 ms: hits, misses, false alarms (F1) | ⚪ EMPTY |
| `signals.cymbal` | event | `float`, 0 to 1, 0 = no hit | A crash or ride cymbal hit on this frame, with its strength. | `drums.pieces.cymbal`: found within 50 ms: hits, misses, false alarms (F1) | ⚪ EMPTY |
| `signals.kick_present` | state | `bool`, true / false | The kick drum keeps coming, whatever its pattern. | `regions.kick_present`: share of the time correct; delay at each edge | 🟢 PRODUCED by `BandKickSignals.update` (with live sound by `LiveKick`, from past kicks only) |
| `signals.kick_level` | value | `float`, 0 to 1 | Level of the low thump of the drums: jumps at each kick, falls back within a fraction of a second; a held bass note reads low. | `curves.kick_db`: follows the truth curve (correlation) and its delay, where two drum separations agree | 🟢 PRODUCED by `KickLevelSignal.update` |

### 6.4 Moments and structure

| Slot | Kind | Type & Range | Meaning | Truth it is graded against | Status |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `signals.drop` | event | `bool`, true / false | The music comes back at full power on this frame. | `drops`: found within one beat: hits, misses, false alarms (F1) | 🔗 BRIDGED from `MusicalContextEngine.is_drop_impact` |
| `signals.section_change` | event | `bool`, true / false | The song moves to a new part on this frame. | `sections.items`: found within one bar: hits, misses, false alarms (F1) | 🟢 PRODUCED by `SectionChangeSignal.update` (about 1.5 s late) |
| `signals.breakdown` | state | `bool`, true / false | The kick has left and the music goes on: the calm before the return. Also true after the last kick of a song, since the return cannot be known. | `regions.breakdown`: share of the time correct; delay at each edge | 🟢 PRODUCED by `BreakdownSignal.update`; with live sound by `music/LiveBreakdown.py` (since 2027-01-01): on about 2 s after the last kick, off at the first deep hit |
| `signals.buildup` | state | `bool`, true / false | Tension is rising toward a drop. | `regions.buildup`: share of the time correct; delay at each edge | 🔗 BRIDGED from `MusicalContextEngine.is_buildup` |
| `signals.riser` | state | `bool`, true / false | The sound keeps getting brighter for several seconds: a sweep, a filter opening. | `regions.riser`: whole climbs: found, missed, false alarms (F1) | 🟢 PRODUCED by `RiserSignal.update` (3.5 s late with live sound) |
| `signals.silence` | state | `bool`, true / false | Nothing is playing. | `regions.silence`: share of the time correct; delay at each edge | 🔗 BRIDGED from `MusicalContextEngine.is_silent` |

### 6.5 Who is playing

| Slot | Kind | Type & Range | Meaning | Truth it is graded against | Status |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `signals.bass_present` | state | `bool`, true / false | A bass line is playing. A low guitar or keyboard can pass for one. | `regions.bass_present`: share of the time correct; delay at each edge | 🟢 PRODUCED by `BassPresentSignal.update` (0.3 s late with live sound) |
| `signals.drums_present` | state | `bool`, true / false | Drums are playing. They are heard through their kick: hi-hats or percussion alone read as no drums. | `regions.drums_present`: share of the time correct; delay at each edge | 🟢 PRODUCED by `DrumsPresentSignal.update` |
| `signals.vocal_present` | state | `bool`, true / false | Someone sings or speaks. A voice is rarely reported where there is none, but about a third of the singing is missed; it can switch more often than the voice does. | `regions.vocal_present`: share of the time correct; delay at each edge | 🟢 PRODUCED by `VocalPresentSignal.update` |
| `signals.other_present` | state | `bool`, true / false | Instruments that are neither drums, bass nor voice are playing: guitars, synths, keyboards. | `regions.other_present`: share of the time correct; delay at each edge | 🟢 PRODUCED by `LayersSignal.update` (0.5 s late with live sound) |
| `signals.bass_level` | value | `float`, 0 to 1 | Level of the bass line, on a fixed scale; most of the kick is left out, a low guitar can still count. | `curves.stem_bass_db`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `BassLevelSignal.update` |
| `signals.drums_level` | value | `float`, 0 to 1 | Level of the percussion: jumps at each drum hit, falls back within a fraction of a second. A hard attack of another instrument is heard too. No automatic gain. | `curves.stem_drums_db`: follows the truth curve (correlation) and its delay, where two drum separations agree | 🟢 PRODUCED by `DrumsLevelSignal.update` |
| `signals.vocal_level` | value | `float`, 0 to 1 | Level of the voice. | `curves.stem_vocals_db`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `VocalLevelSignal.update` (0.2 s late with live sound) |
| `signals.other_level` | value | `float`, 0 to 1 | Level of the instruments that are neither drums nor bass (guitars, keyboards, synths), on a fixed scale; the voice is mostly left out, it can still count. | `curves.stem_other_db`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `OtherLevelSignal.update` |
| `signals.layers` | value | `int`, 0 to 4 | How many of the four families (drums, bass, voice, other) are playing. | `curves.layers`: share of the time equal to the count of the four `*_present` lanes, where two tools agree on all four | 🟢 PRODUCED by `LayersSignal.update` |

### 6.6 Sound

| Slot | Kind | Type & Range | Meaning | Truth it is graded against | Status |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `signals.loudness` | value | `float`, 0 to 1 | How loud the whole music is: its level on a fixed scale from -50 dB below full scale (0) to -5 dB (1), 0.22 per 10 dB, with no automatic gain (turning the input down lowers it). | `curves.loud_db`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `LoudnessSignal.update` |
| `signals.band_sub` | value | `float`, 0 to 1 | Level of the deepest sounds, under 60 Hz, on a fixed scale from -60 dB below full scale (0) to -10 dB (1), 0.2 per 10 dB, with no automatic gain; not comparable with the three other bands, whose scale follows the song. The edge is soft: a strong note at 65 Hz still reads fairly high. | `curves.sub_db`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `SubLevelSignal.update` |
| `signals.band_bass` | value | `float`, 0 to 1 | Level of the bass range, 60 to 250 Hz. | `curves.bass_db`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `BandKickSignals.update` |
| `signals.band_mid` | value | `float`, 0 to 1 | Level of the middle range, 250 Hz to 4 kHz. | `curves.mid_db`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `BandKickSignals.update` |
| `signals.band_high` | value | `float`, 0 to 1 | Level of the treble, above 4 kHz. | `curves.high_db`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `BandKickSignals.update` |
| `signals.brightness` | value | `float`, 0 to 1 | Whether the sound is dark (0) or bright (1): where its weight sits between low and high frequencies, on a fixed scale from 100 Hz (0) to 3.2 kHz (1), 0.2 per octave. `None` while nothing sounds. | `curves.bright_oct`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `BrightnessSignal.update` |
| `signals.fullness` | value | `float`, 0 to 1 | How much of the frequency range is busy: low when the music is sparse, high when everything plays. | `curves.fullness`: follows the truth curve (correlation) and its delay | 🟢 PRODUCED by `FullnessSignal.update` |

### 6.7 Harmony

| Slot | Kind | Type & Range | Meaning | Truth it is graded against | Status |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `signals.chord` | state | `str`, a chord name such as G#:min, or N for no chord | The chord being played, as a major or minor chord. | `chords.items`: share of the time with the right chord | 🟢 PRODUCED by `ChordSignal.update` (0.3 s late with live sound) |

### 6.8 The song

| Slot | Kind | Type & Range | Meaning | Truth it is graded against | Status |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `signals.style` | state | `str`, rock and roll, pop, electro, techno, other | What kind of music is playing, over the last 2 minutes at most. Pop is almost never said; electro and techno are close. `None` for the first 10 s of sound, and always without the network file (`tools/get_style_network.py`) or `onnxruntime`. | `style.name`: share of the time with the style of the whole song | 🟢 PRODUCED by `StyleSignal.update` (a new style about 8 s after a new song, sometimes 45 s) |
