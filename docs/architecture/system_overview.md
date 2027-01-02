# System Architecture Overview

> **Location:** `docs/architecture/system_overview.md` (Tier 1 Canonical Specification)  
> **Enforcing Axioms:** [AXIOM-01](../axioms/AXIOM-01_FRAME_BUDGET.md), [AXIOM-02](../axioms/AXIOM-02_ZERO_ALLOCATION.md), [AXIOM-07](../axioms/AXIOM-07_CODE_GOVERNANCE.md), [AXIOM-09](../axioms/AXIOM-09_PLATFORM_AGNOSTIC_DSP.md)

Vialactée is an asynchronous, real-time Python orchestration server and audio-visual DSP engine designed to run on a Raspberry Pi 4B (and desktop simulation environments) to drive an interactive, mathematically mapped LED chandelier (1,304 WS2812B LEDs across 11 spatial segments).

People use it through the app: the pages in [`app/`](../../app/), served by Light Guard ([`light_guard/`](../../light_guard/)), a separate program that owns the PIN, the brightness and the light sent to the lamps. `try_the_app.bat` starts both and opens the app. Its places are Tonight, Create and Setup ([`docs/contracts/app_contract.md`](../contracts/app_contract.md)). The old web page `wabb-interface/` is off by default.

---

## 1. Top-Level Execution Pipeline

```mermaid
graph TD
    %% External Inputs
    subgraph Inputs [External Audio & UI]
        App["The App (app/, in a browser)"]
        Wabb["Wabb-Interface (Old Web Page, Off by Default)"]
        RoomAudio["Live Audio (Computer Sound / Line Input / USB)"]
    end

    %% Network & Audio Ingestion Layer
    subgraph Connectors [Connectors Layer]
        Conn["Connector (aiohttp REST / WebSocket :8080)"]
        Mic["Local_Microphone (Live Sound of Every Input)"]
        Door["App_Door (127.0.0.1:9012)"]
    end

    Guard["Light Guard (Separate Program, :8020)"]
    App -->|"PIN, Questions & Actions"| Guard
    Guard -->|"Passes On Questions & Actions"| Door
    Door --> ModeMaster
    HwFac -->|"Light Guard Mode: Pictures"| Guard
    Guard -->|Art-Net| Lamps["LED Controller"]

    Wabb -->|WebSocket Instructions| Conn
    Conn -->|State Snapshots (<= 10Hz)| Wabb
    RoomAudio --> Mic

    %% Music Analysis Sector (Sealed Room)
    subgraph Music [Music Analysis Sector - music.api]
        ListenerFacade["Listener (Facade & Optional 5.0s Lookahead Queue)"]
        AudioIngest["AudioIngestion (Dual-Res Mel: 16 & 32 Bands)"]
        AudioAnalyz["MultiBandOnsetAudioAnalyzer (32-Band Onset Engine)"]
        ContextEng["MusicalContextEngine (3-Tier Musical Context)"]
    end

    %% Core Processing Engine
    subgraph Core [Core Orchestration Engine]
        ModeMaster["Mode_master (Central Orchestrator)"]
        MoodSvc["mood.api (MoodService: Palettes & Scene Modifiers)"]
        TransBridge["TransitionBridge -> transitions.api (TransitionService)"]
    end

    Mic -->|Raw PCM Push + Analyzer Steps (60 per second of music)| ListenerFacade
    Conn -->|Commands & Overrides| ModeMaster
    ModeMaster -->|State Dirty & Snapshots| Conn
    ListenerFacade -->|PCM Chunks| AudioIngest
    AudioIngest -->|32-Band Mel Energies| AudioAnalyz
    AudioIngest -->|16-Band Smoothed FFT & Power| ListenerFacade
    AudioAnalyz -->|Live & Delayed Rhythm Signals| ContextEng
    ContextEng -->|3-Tier Context| ListenerFacade
    ListenerFacade -->|Delayed FFT & MusicalContext| ModeMaster
    ModeMaster -->|MusicalContext Scene| MoodSvc
    ListenerFacade -->|MusicSnapshot| TransBridge
    TransBridge -->|TransitionOrders| ModeMaster
    TransBridge -->|PaletteRequest| MoodSvc

    %% Visual Rendering Layer
    subgraph Visuals [Visual Animation Pipeline]
        Mode["Mode Subclasses (18 Active Modes)"]
        Seg["Segment (Logical LED Strip)"]
        TransEng["transitions.engine (Spatial Blends)"]
    end

    MoodSvc -->|Shared mood_colors & mood_modifiers| Mode
    ModeMaster -->|Update Ticks (30 FPS)| Seg
    Seg -->|Queries Transition State| TransBridge
    Seg -->|Renders Mode Animation| Mode
    Mode -->|Mutates RGB Buffer| Seg
    Seg -->|Applies Spatial Masks| TransEng
    Seg -->|Flushes Frame Arrays| HwFac

    %% Hardware Output Layer
    subgraph Hardware [Hardware Abstraction]
        HwFac["HardwareFactory (Channel Allocator)"]
        UDP["Udp_Sender (UDP Port 9001/9002)"]
        FakeESP["Fake_ESP32 Subprocess -> Fake_leds (Pygame Window)"]
        PhysESP["Physical ESP32 Microcontroller"]
        Rpi["Rpi_NeoPixels (Direct GPIO SPI Fallback)"]
    end

    HwFac -->|Simulation Mode| UDP
    HwFac -->|ESP32 Network Mode| UDP
    HwFac -->|Raspberry Pi GPIO Mode| Rpi
    UDP -->|UDP 127.0.0.1:9001/9002| FakeESP
    UDP -->|UDP esp32_ip:9001/9002| PhysESP
```

---

## 2. Real-Time Async Execution Model

1. **The 30.0 FPS Visual Loop:**
   - Managed in `Mode_master.update()`.
   - Budget: 33.33 ms frame period, $\le 23.5\text{ ms}$ total compute on Pi 4B: two analyzer steps of $\le 3.5\text{ ms}$ and a display loop of $\le 16.5\text{ ms}$, never above $20.0\text{ ms}$ (AXIOM-01).
   - Hot-path operations are zero-allocation NumPy slice assignments (AXIOM-02).
2. **The 60.0 Hz Audio Onset Sampling:**
   - Audio feature extraction in `music/MultiBandOnsetAudioAnalyzer.py` samples at 60 Hz to ensure precise onset detection.
   - The analyzer is stepped by the audio connector, one step per 735 samples of audio (`connectors/Local_AudioFile.py` for a file, `connectors/Local_Microphone.py` for live sound), not by the visual loop. `Mode_master.update()` steps it only when no audio connector does, and calls `listener.begin_display_frame()` once per frame so that a signal lasting one step (a beat, a drop landing) is seen for exactly one frame (see [`docs/architecture/audio_pipeline.md`](./audio_pipeline.md) §1.1).
   - Once per step the same analyzer writes thirty slots of `listener.signals` at speaker time: `kick`, `kick_present`, `no_beat`, `band_bass`, `band_mid`, `band_high` through `music/BandKickSignals.py`, `brightness` through `music/BrightnessSignal.py`, `loudness` through `music/LoudnessSignal.py`, `fullness` through `music/FullnessSignal.py`, `kick_level` through `music/KickLevelSignal.py`, `beat_strength` through `music/BeatStrengthSignal.py`, `band_sub` through `music/SubLevelSignal.py`, `drums_level` through `music/DrumsLevelSignal.py`, `breakdown` through `music/BreakdownSignal.py`, `bass_level` through `music/BassLevelSignal.py`, `other_level` through `music/OtherLevelSignal.py`, `vocal_present` through `music/VocalPresentSignal.py`, `drums_present` through `music/DrumsPresentSignal.py`, `snare` through `music/SnareSignal.py`, `hat` through `music/HatSignal.py`, `bass_present` through `music/BassPresentSignal.py`, `chord` through `music/ChordSignal.py`, `vocal_level` through `music/VocalLevelSignal.py`, `other_present` and `layers` through `music/LayersSignal.py`, `riser` through `music/RiserSignal.py`, `beats_per_bar` through `music/BeatsPerBarSignal.py`, `section_change` through `music/SectionChangeSignal.py`, `style` through `music/StyleSignal.py`, and `bar_position` through `music/BarPositionSignal.py` (see [`docs/contracts/music_analyzer_contract.md`](../contracts/music_analyzer_contract.md) §6).
   - The tempo it reports (`effective_bpm`, copied to `listener.bpm`) is the lowest plausible one: `music/TempoOctaveJudge.py` halves a fast tempo when half of it fits the music nearly as well. Since 2026-12-09 the main analyzer's planned beats follow it (`music/BeatPlanner.py`): where the judge has said "half" over most of the last 15 s and the beats run at 140 BPM or more, every other beat is played, the half with the most hats, snares and kick together.
   - Live sound is the default: there is no delay, and `music/LiveBeatPlanner.py` predicts each beat ahead (AXIOM-05). As an option (`spotify`, `spotify_aux`, `aux` presets), a 5.0-second delay queue gives a look-ahead, with the beat phase back-projected to speaker time $T_{\text{speaker}}$.
3. **Decoupled Telemetry:**
   - `Connector.on_frame_tick()` executes in 0.0 ms when no clients are connected.
   - When clients are active, updates broadcast on state mutations (`mode_master._state_dirty`), transition edges, or a 1.0 Hz background heartbeat (AXIOM-04).
