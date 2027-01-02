# Configuration Master Reference (`configuration_schemas.md`)

> **Location:** `docs/reference/configuration_schemas.md` (Tier 1 Canonical Specification)  
> **Scope:** Comprehensive reference guide to every configuration file, parameter, environment flag, hardware profile, audio preset, and segment topology in the *Vialactée* project.

---

## 1. Architecture of the Configuration Subsystem

Vialactée uses a centralized, dynamic configuration architecture. Configuration is split into three main layers:

```mermaid
graph TD
    AppConfig["config/app_config.json<br/>(Master Settings, Audio, Hardware, Profiler, mode_settings)"]
    ModesConfig["config/modes.json<br/>(Mode Registry)"]
    SegmentsConfig["config/segments_full.json<br/>config/segments_small.json<br/>(Physical Geometry + UI Topology)"]

    Mgr["config/Configuration_manager.py<br/>(Dynamic Path & Audio Resolver)"]

    AppConfig --> Mgr
    ModesConfig --> Segment["core/Segment.py"]
    SegmentsConfig --> Mgr

    Mgr --> Main["Main.py"]
    Main --> Listener["music/Listener.py"]
    Main --> AudioAnalyzer["music/AudioAnalyzer.py"]
    Main --> LocalMic["connectors/Local_Microphone.py"]
    Main --> ModeMaster["core/Mode_master.py"]
    ModeMaster --> Segment
    Main --> HwFactory["hardware/HardwareFactory.py"]
```

### Invariant Rules
1. **Never Hardcode File Paths:** Never import static strings like `"config/segments_full.json"`. Always use:
   * `config.chandeliers.load_layout(infos)`: the drawing of the open chandelier (AXIOM-03)
2. **Synchronized `infos` Dictionary:** In `Main.py`, `app_config.json` is loaded into a dictionary (`infos`), passed to `Configuration_manager.resolve_audio_config(infos)`, and then passed into subsystems (`Listener`, `Local_Microphone`, `Mode_master`, `HardwareFactory`).
3. **Live Persistence:** Changes made to `luminosity`, `sensibility`, `auto_transition_time` or the per-mode `mode_settings` via the Web UI are persisted back to `config/app_config.json` by `Mode_master` (debounced atomic write through `AppConfigStore`).

---

## 2. Master Configuration: `config/app_config.json`

The root configuration file governing server launch, audio ingestion, hardware drivers, and profiling.

### Full Schema Reference Table

| Key | Type | Default | Accepted Values | Subsystem | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `audio_preset` | string | `"mic"` | `"mic"`, `"live_computer"`, `"live_aux"`, `"live_usb"`, `"spotify"`, `"spotify_aux"`, `"aux"`, `"custom"` | `Configuration_manager`, `Local_Microphone`, `AudioAnalyzer` | High-level audio routing preset. Automatically sets device IDs, channels, and delay. |
| `useMicrophone` | boolean | `true` | `true`, `false` | `Local_Microphone`, `AudioIngestion` | Master switch for audio capture. If `false`, audio ingestion is disabled entirely. |
| `input_device_id` | int / string / null | `null` | Device index or partial name | `Local_Microphone` | Explicit input audio device override. Ignored unless preset is `"custom"` or device not found. |
| `output_device_id` | int / string / null | `null` | Device index or partial name | `Local_Microphone` | Explicit output audio device override for delayed lookahead playback. |
| `fakeDelay` | float | `0.0` | $\ge 0.0$ (typically `0.0` or `5.0`) | `AudioAnalyzer`, `Listener`, `Local_Microphone` | Lookahead anticipation duration in seconds: `0.0` is live sound, the default; `"spotify"`, `"spotify_aux"` and `"aux"` set `5.0`. When $> 0$, audio is delayed before speaker output. |
| `live_input_name` | string / null | `null` | Part of a device name | `Configuration_manager`, `Local_Microphone` | With a `live_*` preset: which input (or, for `live_computer`, which output) to listen to, when the right one is not found alone. Also `--live-name`. |
| `live_input_latency` | object | `{}` | `{"computer": s, "aux": s, "usb": s}` | `Local_Microphone` | Seconds between the music being heard and its sound reaching the program, beyond what the sound card reports, for each `live_*` input. To be measured once per computer (slow-motion video): on Windows the reported times are not reliable. Without it the lights come that much late. |
| `hardware_profile` | string | `"full"` | `"full"`, `"small"` | `Configuration_manager`, `HardwareFactory`, `Mode_master` | Physical chandelier profile. `"full"` (1,304 LEDs, 11 segs, 2 channels) or `"small"` (249 LEDs, 3 segs, 1 channel). |
| `HARDWARE_MODE` | string | `"auto"` | `"auto"`, `"simulation"`, `"esp32"`, `"rpi"`, `"light_guard"` | `HardwareFactory` | Hardware execution mode. See Section 4 for driver resolution logic. |
| `esp32_ip` | string | `"192.168.0.26"` | IPv4 string | `HardwareFactory`, `Udp_Sender` | Target IP address of the physical ESP32 controller when in `"esp32"` or `"auto"` mode. |
| `startServer` | boolean | `false` | `true`, `false` | `Main.py`, `Connector` | If `true`, starts the aiohttp REST and WebSocket server on `0.0.0.0:8080`. |
| `startWebApp` | boolean | `true` | `true`, `false` | `Main.py` | If `true` (and `startServer` is true), automatically runs `npm run dev` to serve Vite UI on `:5173`. |
| `show_music_analyser_panel` | boolean | `true` | `true`, `false` | `Main.py`, `Fake_leds` | In simulation, overlays the real-time DSP HUD (FFT bands, flux, BPM, beat triggers) on Pygame. |
| `luminosity` | int | `50` | `0` to `100` | `AudioIngestion`, `Mode_master` | Master brightness percentage. Persisted across sessions when altered via Web UI. |
| `sensibility` | int | `50` | `1` to `100` | `AudioIngestion`, `Mode_master` | Audio sensitivity gain percentage. Lower = less reactive, higher = triggers on quiet sounds. |
| `style_choice` | bool | `true` | `true`, `false` | `transitions` (style) | Whether the style and the energy of the music count when modes and transitions are drawn. Changed live from the Live Deck or the desktop panel (hotkey `S`) and persisted. Absent from the file until it is changed. |
| `auto_transition_time` | int | `80` | $\ge 10$ (seconds) | `Mode_master`, `transitions` (director) | Interval between automatic timer-driven transitions. Changed live from the Live Deck and persisted. |
| `startup_grace_period` | float | `3.0` | $\ge 0.0$ (seconds) | `transitions` (director) | Initial stabilization grace period upon boot where automatic and musical transitions are suppressed. |
| `analyzer_model` | string | `"MultiBandOnsetAudioAnalyzer"` | `"DyadicMetricalAudioAnalyzer"`, `"MultiBandOnsetAudioAnalyzer"`, `"AudioAnalyzer"` | `Listener`, `Mode_master`, `mode_studio`, `music_studio` | Active rhythm tracking model instantiated by `Listener`. `"MultiBandOnsetAudioAnalyzer"` (default, the main analyzer since 2026-11-27) provides 32-band onset derivatives and anti-phase disambiguation, plays beats planned on the onsets (`music/BeatPlanner.py`, since 2026-12-04), and writes the twelve signals `no_beat`, `bar_position`, `beat_strength`, `kick`, `kick_present`, `kick_level`, `band_bass`, `band_mid`, `band_high`, `brightness`, `loudness`, `fullness` of `listener.signals`; `"DyadicMetricalAudioAnalyzer"` (the default until 2026-11-27) is the same model plus a metrical sub-pulse arbiter that inserts half-beats and can double the reported tempo; `"AudioAnalyzer"` provides the single-ODF baseline and does not write the twelve signals; unknown names log a warning and use the default. |
| `log_level` | string | `"INFO"` | `"DEBUG"`, `"INFO"`, `"WARNING"`, `"ERROR"` | `Main.py` | Logger verbosity level for console and `vialactee.log` rotating file handler. |
| `led_latency` | float | `0.0` | Seconds (float) | `BaseAudioAnalyzer` | LED pipeline lag: time between a frame command and the light being visible (ESP32 transport, strip refresh). Calibrated constant. |
| `audio_output_latency` | float | `0.0` | Seconds (float) | `BaseAudioAnalyzer` | Speaker/DAC lag: time between the sample leaving the DAC and the sound being heard (e.g. wired ~0.01, Bluetooth ~0.15-0.25). The analyzers use the net `hardware_latency = led_latency - audio_output_latency` (see AXIOM-05). The former `latency` key is removed and ignored. |
| `output_latency_by_device` | object | `{}` | `{"<part of device name>": seconds}` | `Configuration_manager` | Optional. After a preset picks the output, the first key found (case-insensitive) in that device's name sets `audio_output_latency`, e.g. `{"JBL": 0.2}` for a Bluetooth speaker. Bluetooth delay is not reported by the driver, so it must be given here. No match leaves `audio_output_latency` unchanged. Not applied with `"custom"`. |
| `decay_base` | float | `0.98` | Float in $(0.90, 0.999)$ | `AudioAnalyzer` | Exponential decay rate applied to ODF peaks and running beat trust. |
| `printCpuFpsInfo` | boolean | `false` | `true`, `false` | `Mode_master`, `Profiler` | If `true`, outputs execution metrics and FPS logs to stdout at profiler intervals. |
| `song` | string / null | `null` | File path or track name | `Main.py`, `Local_AudioFile` | Path or name of local MP3/WAV file for direct audio playback with hardware parity. |
| `audio_file` | string / null | `null` | File path or track name | `Main.py`, `Local_AudioFile` | Alias for `song`. |
| `loop` | boolean | `false` | `true`, `false` | `Local_AudioFile` | If `true`, loops the current track indefinitely instead of cycling playlist. |
| `mode_settings` | object | absent | `{"<Mode name>": {"<setting key>": value}}` | `Mode_master`, `AppConfigStore` | Optional. Live per-mode setting overrides written by the Mode Settings page and merged over each mode's declared defaults at startup. Created on first edit; see Section 8. |
| `midi` | object | absent | `{"port", "channel", "note", "clock", "console_latency"}` | `Main.py`, `Midi_beat` | Optional. One MIDI note on each beat, and the MIDI clock, for a lighting console: [`docs/manuals/midi.md`](../manuals/midi.md). |
| `profiler` | object | `{...}` | JSON object | `Profiler` | Detailed loop profiling configuration. See Section 5. |

---

## 3. Audio Presets (`audio_preset`)

The `"audio_preset"` setting automates audio input and output device selection and sets the appropriate delay mode without requiring manual device IDs.

**Live sound is the default** (`"mic"`, and the `live_*` presets): no look-ahead, only the sound heard so far. Presets 1 to 3 are the option with 5 s of look-ahead, for places where the program plays the music itself, such as a bar. A song file (`--song`) always goes to the output Windows is set to use, or the one the preset picks, with that output's `output_latency_by_device`; it is analyzed live unless the preset is one of the three.

```json
{
    "audio_preset": "mic"
}
```

### Supported Presets Detailed

#### 1. `"spotify"` (Option — Spotify In, Windows Output with 5s Prediction)
* **Goal:** Play Spotify on your computer, analyze 5s ahead for predictive lights, and play out with 5s delay through **the output Windows is set to use** (built-in speakers, or a Bluetooth speaker once you select it in Windows).
* **Input Device:** Virtual Audio Cable (`"Line 1 (Virtual Audio Cable)"` / `"CABLE Output"`).
* **Output Device:** The Windows default output, unless it is the virtual cable; then the first device named `"speakers"` / `"haut-parleur"`.
* **Bluetooth:** Connect the speaker and select it in Windows *before* starting the program (the device list is read once at startup). Add its delay with `output_latency_by_device`, e.g. `{"JBL": 0.2}`, and adjust by ear.
* **`fakeDelay`:** `5.0s`.
* **Setup Required:** In Windows Volume Mixer, route Spotify's output to *Line 1 (Virtual Audio Cable)*. Make sure Python's volume is set to 100%.

#### 2. `"spotify_aux"` (Spotify In, AUX Jack Out with 5s Prediction)
* **Goal:** Play Spotify on your computer, analyze 5s ahead for predictive lights, and play out through the **3.5mm AUX jack** to an external sound system / speakers with 5s delay.
* **Input Device:** Virtual Audio Cable (`"Line 1 (Virtual Audio Cable)"` / `"CABLE Output"`).
* **Output Device:** AUX / Headphone Jack (`"Speakers 2"`, `"Casque"`, `"Headphones"`, or external output). This preset picks the output by its name (then the first device named `"speakers"` / `"haut-parleur"`); it does not follow the Windows default output. `output_latency_by_device` still applies to the output it picks.
* **`fakeDelay`:** `5.0s`.
* **Setup Required:** In Windows Volume Mixer, route Spotify's output to *Line 1 (Virtual Audio Cable)*. Connect external sound system to the 3.5mm AUX jack.

#### 3. `"aux"` (External Player / Phone into AUX Jack with 5s Prediction)
* **Goal:** An external phone, DJ deck, or instrument is plugged into the computer's 3.5mm jack.
* **Input Device:** Line In / Mic In (`"line in"`, `"entrée ligne"`, `"aux"`).
* **Output Device:** The Windows default output, unless it is the virtual cable; then the first device named `"speakers"`, `"haut-parleur"`, `"line out"`, `"casque"` or `"headphones"`.
* **Bluetooth:** As for `"spotify"`: select the speaker in Windows before starting, and give its delay with `output_latency_by_device`.
* **`fakeDelay`:** `5.0s`.
* **Audio Flow:** Audio enters through the 3.5mm jack, is analyzed 5s in advance, and plays out of the speakers 5 seconds later in sync with the chandelier.

#### 4. `"mic"` (Default — Ambient Room Microphone, Real-Time)
* **Goal:** Chandelier reacts to live music or voices in the room via the laptop/PC microphone.
* **Input Device:** Default system microphone.
* **Output Device:** `None` (read-only `sd.InputStream`, output muted to prevent room acoustic feedback).
* **`fakeDelay`:** `0.0s`. The next beat is guessed ahead (`music/LiveBeatPlanner.py`).
* **Latency:** set `led_latency` to the time between a picture being computed and its light (display loop, network, controller, lamp), or the light comes that much late. `audio_output_latency` is set to `0`: the sound heard is not this computer's.
* **Command line:** `python Main.py --mic` selects this preset whatever `audio_preset` says, except `"custom"`.

#### 5. `"live_computer"`, `"live_aux"`, `"live_usb"` (Music Heard Directly — Real-Time)
* **Goal:** the music is never delayed: a DJ or a player on this computer, on the aux input, or on a USB sound input.
* **Command line:** `python Main.py --live computer`, `--live aux` or `--live usb`, whatever `audio_preset` says. `--live-name "part of its name"` (or `live_input_name`) picks the device when the right one is not found alone.
* **`live_computer`** (Windows only, library `PyAudioWPatch`): records what the Windows default output plays, without a virtual cable (`connectors/Computer_sound.py`). Select the output in Windows *before* starting. `output_latency_by_device` applies, as the sound is heard after the speaker's own delay.
* **`live_aux`:** the first input named `"line in"`, `"entrée ligne"` or `"aux"`, one that is not USB if there is a choice. **`live_usb`:** the first input with `"usb"` in its name, webcams left out. If none is found, no other input is taken (it could be the room's microphone): the log lists the inputs, and the program looks again until it appears. `audio_output_latency` is set to `0`.
* **Channels:** the first two of the device are read.
* **`fakeDelay`:** `0.0s`, the next beat is guessed ahead; `led_latency` as for `"mic"`, and `live_input_latency` for the input's own delay.
* **Pulled out:** the calm look plays, and the input is opened again by itself when it is back (`docs/architecture/audio_pipeline.md` §1.1).
* **Test:** `python -m research.scoreboard.live_input` plays known songs into the input and compares with the same songs read from files.

* **From the app:** the page Sound and lamps chooses the input, its device and its delay. `sound_input.json` (folder `config`) keeps them and wins over the command line and this file, until the program is started with other options (`core/SoundInput.py`).

#### 6. `"custom"` (Manual Hardware Control)
* **Goal:** Explicit manual device routing.
* **Behavior:** `resolve_audio_config` will not touch your config. It strictly uses whatever `input_device_id`, `output_device_id`, and `fakeDelay` you write in `app_config.json`.

---

## 4. Hardware Driver Modes (`HARDWARE_MODE`)

The `HARDWARE_MODE` setting in `app_config.json` dictates how frames generated by `Mode_master` are dispatched to LEDs.

```json
{
    "HARDWARE_MODE": "auto",
    "hardware_profile": "full",
    "esp32_ip": "192.168.0.26"
}
```

### Driver Resolution Options:

| Mode | On Windows | On Raspberry Pi | Purpose |
| :--- | :--- | :--- | :--- |
| `"auto"` (Default) | Spawns `Fake_ESP32` UDP listener and opens Pygame simulation window. | Uses `Udp_Sender` to stream packets to `esp32_ip`. | Zero-config cross-platform default. |
| `"simulation"` | Spawns `Fake_ESP32` subprocess listening on `127.0.0.1:9001/9002` + Pygame GUI. | Same as Windows (launches X11 Pygame GUI). | Forced local visualizer. |
| `"esp32"` | Sends UDP packets over network to `esp32_ip` ports 9001/9002 and spawns the compact `Fake_ESP32 --hud-only` control panel (Segment Modes with per-segment `<` `>` mode pickers + Transition Tester + Show Control HOLD / LIVE switch, hotkey `H`). | Sends UDP packets over network to `esp32_ip` ports 9001/9002 (skips GUI when headless). | Production network streaming to microcontroller. |
| `"rpi"` | Falls back to simulation with warning. | Uses direct GPIO DMA NeoPixels (`board.D21`, `board.D18`) via `rpi_ws281x`. | Legacy direct GPIO connection on Raspberry Pi. |
| `"light_guard"` | Hands pictures to Light Guard, a separate program (`python -m light_guard`). No control panel opens: the full app (`app/`) and the phone page do that work. The engine starts at 100% brightness. | Same (not tested). | Art-Net controllers. Also `Main.py --light-guard`. Settings in `config/light_guard.json`: see [`docs/manuals/light_guard.md`](../manuals/light_guard.md). |

### Channel Specification Overrides
When using multiple LED channels, `HardwareFactory` defaults to:
* **Full Profile**: Channel 1 (785 LEDs, port `9001`, pin `D21`), Channel 2 (519 LEDs, port `9002`, pin `D18`). Total: 1,304 LEDs.
* **Small Profile**: Channel 1 (249 LEDs, port `9001`, pin `D21`). Total: 249 LEDs.

You can override channel counts and ports in `app_config.json`:
* `led_count1`, `led_count2`
* `led_port1`, `led_port2`
* `led_pin1`, `led_pin2`

---

## 5. Performance Profiler Configuration (`profiler`)

Granular loop profiling parameters inside `app_config.json`:

```json
"profiler": {
    "interval_seconds": 5.0,
    "format": "dashboard",
    "target_fps": 30,
    "alert_threshold_ms": 20.0,
    "track_slowest_mode": true
}
```

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `interval_seconds` | float | `5.0` | Time between profiler output summaries in stdout. |
| `format` | string | `"compact"` | Output style: `"compact"` (single-line summary), `"dashboard"` (ASCII box metrics), or `"alerts_only"` (silent unless a frame exceeds `alert_threshold_ms`). |
| `target_fps` | int | `30` | Expected render framerate baseline for calculating overhead percentages (Governed by AXIOM-01). |
| `alert_threshold_ms` | float | `20.0` | Frame execution time (in ms) above which an alert warning is logged (Governed by AXIOM-01). |
| `track_slowest_mode` | boolean | `true` | Tracks and displays the mode that consumed the most CPU time over the interval. |

---

## 6. Mode Registry & Fingerprints: `config/modes.json`

Maps human-readable visual mode names to Python module/class names in `/modes/`, and serves as the single source of truth for each mode's 4-float `dna` vector and controlled `tags` vocabulary.

```json
{
  "vocabulary": {
    "lead":   { "single": true, "values": ["beat", "level", "spectrum", "transient"] },
    "axis":   { "single": true, "optional": true, "values": ["vertical", "horizontal"] },
    "form":   { "single": true, "values": ["field", "bar", "wave", "head", "sparkle", "flash"] },
    "origin": { "single": true, "values": ["center", "bottom", "sweep", "global", "scatter"] },
    "color":  { "single": true, "values": ["own-hue", "palette"] },
    "layer":  { "single": true, "values": ["bed", "pulse", "meter", "accent"] }
  },
  "standard_modes": [
    {
      "name": "Rainbow",
      "module": "Rainbow_mode",
      "class": "Rainbow_mode",
      "dna": { "energy": 0.35, "punch": 0.10, "rhythm": 0.20, "complexity": 0.30 },
      "when": { "style": 0, "moment": 0 },
      "tags": ["lead:spectrum", "form:field", "origin:global", "color:own-hue", "layer:bed"]
    }
  ]
}
```

* **Two Lists:** `standard_modes` holds the 18 modes drawn segment by segment; `global_modes` holds the 20 Global Modes (`IS_GLOBAL = True`, see [`docs/contracts/global_mode_contract.md`](../contracts/global_mode_contract.md)) drawn on the whole chandelier at once, with the same entry format. Every segment loads both lists; the transition sector casts from `standard_modes`, or from `global_modes` when the global scope is selected.
* **Dynamic Discovery:** `Mode_master` reads `modes.json` at startup, dynamically imports `modes.<module>.<class>`, and passes `ModeProfile(name, dna, tags)` into `TransitionService` via `TransitionBridge.build_mode_profiles()`.
* **When it comes up (`when`):** the music that suits an effect. `style` from `-2` (rock) through `0` (everything) to `2` (electronic); `moment` from `-1` (calm) through `0` (any) to `1` (strong); `techno` (optional) replaces `style` for techno alone. It only makes the effect more or less likely, never impossible: [`transitions/when.py`](../../transitions/when.py). These are the first places, guessed and not checked by the owner. The ones moved in the app (page Create) are kept in the saved setup and win ([app contract, section 4](../contracts/app_contract.md)). The transitions have theirs in `transitions/catalog/`.
* **Vocabulary Enforcement:** `tests/test_mode_helpers.py` verifies that every mode in `standard_modes` defines valid `dna` floats in `[0.0, 1.0]`, carries valid `namespace:value` tags matching `vocabulary`, and has `lead:<X>` matching its Python `LEAD` constant.

---

## 7. Physical Geometry, Tags & UI Topology: `segments_full.json` & `segments_small.json`

The two chandeliers that come with the app. A drawing made on the Chandelier page has the same content once read, but is saved on that computer only ([shape](../contracts/app_contract.md)). `config/chandeliers.py` is the only reader. `middle`, `room` and `column` are optional: worked out from the positions when they are missing.

### Segment Definition Schema

```json
{
  "vocabulary": {
    "tier": { "single": true, "optional": true, "values": ["canopy", "mid", "low"] },
    "half": { "single": true, "optional": true, "values": ["left", "right"] },
    "pos":  { "single": true, "optional": true, "values": ["outer", "inner"] },
    "size": { "single": true, "optional": true, "values": ["long", "medium", "short"] }
  },
  "segs_1": [
    {
      "id": "v4",
      "name": "Segment v4",
      "size": 133,
      "orientation": "vertical",
      "tags": ["half:right", "pos:outer"],
      "start": { "x": 6, "y": 4 },
      "step": { "x": 0, "y": -0.030303030303030304 },
      "order": 0,
      "channel": 1,
      "ui": { "col": 7, "row": 2, "w": 1, "h": 4, "color": "#4A90E2" }
    }
  ]
}
```

* **Physical Geometry & Tags (for spatial transitions, coherence rules & visualizer):**
  * `size` (or `length`): Number of physical LEDs on this strip.
  * `orientation`: `"horizontal"`, `"vertical"`, `"vertical_up"`. (LED 0 is the lowest one, whatever the wire: AXIOM-03). Also exposed implicitly as `orientation:vertical` / `orientation:horizontal` to coherence rules.
  * `tags`: Controlled geometry tags (`tier:canopy|mid|low`, `half:left|right`, `pos:outer|inner`, `size:long|medium|short`) used by `transitions/policy.py` and `transitions/stagger.py`.
  * `start` & `step`: 2D spatial coordinate vectors used by `Configuration_manager.get_segment_coordinates()` to compute spatial wave effects across strips.
  * `channel`: Hardware output channel (1 or 2).
* **UI Grid Topology (for Wabb React Interface):**
  * `ui.col`, `ui.row`, `ui.w`, `ui.h`: Studio grid positioning and sizing in the topology designer.
  * `ui.color`: Display accent color on the web interface.
* **`cables` Array (Top-level):**
  * Defines Bezier curve connections (`start`, `end`, `cp1`, `cp2`) rendered as patch cables on the Web UI.

---

## 8. Mode Coherence Policy (`config/coherence_full.json`, `config/coherence_small.json`) & Persisted Mode Settings (`mode_settings`)

Mode allocation at startup (`allocate_initial`) and on every transition (`cast_transition`) is governed by the declarative coherence policy loaded via `config/coherence_loader.py` and validated against [`config/coherence.schema.json`](../../config/coherence.schema.json) and `transitions/policy.py`:

* **`settings`:** `maxDifferentModes` (global active mode budget, default `3` on full, `2` on small), `temperature` (`1.0`), `memoryDepth` (`8`), `repeatPenalty` (`3.0`), plus optional `partialRerollProb` (`[0.0, 1.0]`, default `0.0`, `0.30` in `coherence_full.json`/`coherence_small.json` to retarget 1–2 groups while keeping others pinned) and `wildcardProb` (`[0.0, 1.0]`, default `0.0`, `0.08` in `coherence_full.json`/`coherence_small.json` to ignore soft rule weights while strictly enforcing `forbid` rules).
* **`zones`:** Disjoint segment zones, each with weighted `groupings` (`[{"id": "...", "weight": 1.0, "groups": [[...]]}]`) that partition the zone's segments into unison groups.
* **`wholeInstallation`** (optional): `{"id": "...", "weight": 0.3, "enabled": true}`. A cross-zone option: with probability `weight / (weight + 1)` (divided down by recency, tracked under the pseudo-zone key `*`) the whole installation is ONE group that plays ONE mode, ignoring every zone grouping; otherwise zones are cut as usual. `id` must differ from all grouping ids; forbid rules and `maxDifferentModes` apply as usual.
* **`rules`:** Declarative constraints and preferences (`[{"id": "...", "when": [{"at"?: "...", "mode"|"tag": "...", "match"?: "any" | "all"}], "effect": "forbid" | "weight": number}]`).

Live per-mode parameter tweaks (Mode Settings page, `set_mode_setting`) are persisted in `config/app_config.json` via `AppConfigStore` under the optional `mode_settings` key, created on the first edit:

```json
{
  "mode_settings": {
    "<Mode name>": { "<setting key>": <value> }
  }
}
```
* At startup the effective value of each setting is: the mode's declared default, overridden by `mode_settings`, then by any live edit in the running session. Values are validated and clamped by `Mode.normalize_setting_value`. See [`docs/architecture/core_orchestrator.md`](../architecture/core_orchestrator.md) (section 2).

### Storage Places: `config/storage_places.json`

A Storage Place says what may play, and where. The file is read at startup by [`core/StoragePlaces.py`](../../core/StoragePlaces.py). A place called `Free`, with no limits, always exists and is the one playing at startup, so it cannot be declared.

```json
{ "places": [ { "name": "Metronome Pillars", "layers": [
  { "group": "pillars", "effect": "Metronome" },
  { "group": "horizontals", "effect": "AUTO", "allowed": ["Rainbow", "Middle Bar"] } ] } ] }
```

* **`group`:** `all`, a zone of the coherence file, a segment tag (`tier:low`) or a segment id. The layers of a place must cover every segment exactly once.
* **`effect`:** a name from `modes.json`, which then never changes, or `AUTO`, the default.
* **`allowed`:** for `AUTO` only, the effects the draw may pick. Empty or absent means every per-segment effect.
* Global modes fill the whole room: they need a single layer on `all`, and cannot share a list with the others.
* Named effects do not count in `maxDifferentModes`. The limit rises to the number of `AUTO` layers when it is lower. A `forbid` rule steers the draw but cannot bring in an effect from outside the list.
* A broken file is logged and leaves only `Free`. A place that cannot play is refused when it is started, with the reason.

---

## 9. Quick Configuration Recipes

### Recipe A: Studio Desktop Testing (Spotify on PC Heard Live, Pygame Simulation)
```json
{
    "startServer": false,
    "useMicrophone": true,
    "audio_preset": "live_computer",
    "HARDWARE_MODE": "simulation",
    "hardware_profile": "small",
    "show_music_analyser_panel": true,
    "log_level": "INFO"
}
```

### Recipe B: Bar with External Sound System (Option: Spotify with 5s Lookahead to AUX)
```json
{
    "startServer": true,
    "startWebApp": true,
    "useMicrophone": true,
    "audio_preset": "spotify_aux",
    "HARDWARE_MODE": "esp32",
    "hardware_profile": "full",
    "esp32_ip": "192.168.1.50",
    "luminosity": 85,
    "sensibility": 60,
    "auto_transition_time": 90
}
```

### Recipe C: Live Band or Guest DJ via AUX Cable
```json
{
    "useMicrophone": true,
    "audio_preset": "live_aux",
    "HARDWARE_MODE": "esp32",
    "hardware_profile": "full",
    "luminosity": 100,
    "sensibility": 50
}
```
