# 🌌 Vialactée

**Vialactée** is an asynchronous, real-time Python orchestration server and audio-visual DSP engine designed to run on a Raspberry Pi 4B (and desktop simulation environments) to drive an interactive, mathematically mapped LED chandelier (1,304 WS2812B LEDs across 11 spatial segments).

It listens in real time to the music that the computer plays, or that comes in by a cable, extracts dual-resolution Mel spectral features and onset derivatives, tracks musical rhythm and tempo with an Anticipation Flywheel ("Oracle"), and animates physical LED strips with zero-allocation NumPy vectorization and smooth spatial transitions.

---

## ⚡ Quick Start

### 1. Requirements & Setup
- Python 3.10+
- Recommended: create a virtual environment (`python -m venv venv && source venv/bin/activate` or `.\venv\Scripts\activate`)
- Install dependencies:
  ```bash
  pip install -r requirements.txt
  ```

### 2. Open the App (Windows)
Double-click `try_the_app.bat`. It starts Light Guard and the engine with the sound that this computer plays, then opens the app in the browser. The Light Guard window shows the PIN. Without a controller chosen in the app, the light goes to simulated lamps. For another input: `try_the_app.bat --live aux` or `--live usb`.

The app has three places:
- **Tonight:** the Scene List, with its two decks and the Cue List, and By hand.
- **Create:** Scenes, Effects, Transitions and Colors. Effects and Transitions have a map that says with which music each one comes up.
- **Setup:** Sound and lamps, Chandelier, What it hears.

The "?" at the top of the app explains each page. For an evening with real lamps, `start_show.bat` also starts Light Guard again if it stops ([Light Guard](./docs/manuals/light_guard.md)). How the app is built: [app contract](./docs/contracts/app_contract.md).

### 3. Run Desktop Simulation (Pygame GUI)
To launch only the engine and the chandelier simulator, for development, with the sound that this computer plays:
```bash
python Main.py --live computer
```
This spawns:
- The async audio ingestion and beat tracking engine.
- The visual modes: 18 standard modes animated segment by segment, and 20 Global Modes that draw on the whole chandelier at once.
- The Pygame visualizer (`hardware/Fake_leds.py`) reconstructing chandelier geometry from `config/segments_small.json` or `config/segments_full.json`.
- The API server of the old web page on `http://localhost:8080`, only if `startServer: true` in `config/app_config.json` (off by default).

#### Sound: where it comes from, where it goes
Set `"audio_preset"` in `config/app_config.json` (all presets: [Audio Presets](./docs/reference/configuration_schemas.md#3-audio-presets-audio_preset)):
- **Live, with no delay (the normal way):** `python Main.py --live computer` (what this Windows computer plays, Spotify included), `--live aux` or `--live usb` (a cable: a sound card, a mixing desk). The program knows only the sound heard so far, and guesses the next beat ahead. To keep one: `"live_computer"`, `"live_aux"` or `"live_usb"`. The app keeps the input chosen in **Sound and lamps**.
- **Microphone:** `"mic"` is still the value in `config/app_config.json`, so `python Main.py` without `--live` listens to the microphone. The installation does not use one.
- **Option, 5 seconds of look-ahead:** the program receives the music, then plays it 5 seconds later, so the lights know what is coming. Only where the program plays the music itself, such as a bar. `"spotify"`: send Spotify to a virtual audio cable in the Windows volume mixer. `"aux"`: a phone or a deck on the line input.
- **An MP3 or WAV file:** `python Main.py --song "Palladium"` (a path, or a name found in `assets/musics/mp3_files/`). Analyzed live too, unless the preset is one with the 5 seconds.
- **Which output:** with `"spotify"` and `"aux"`, and for a file, the sound goes to the output Windows is set to use. `"spotify_aux"` picks a headphone or line output by its name instead.
- **Bluetooth speaker:** connect it and select it as the Windows output *before* starting the program (the device list is read once at start). A Bluetooth speaker plays late and its driver does not say by how much: give the delay in `"output_latency_by_device"`, for example `{"JBL": 0.2}` (part of the device name, seconds), and adjust by ear.

### 4. Run Fast CI & Governance Verification
```bash
python -m pytest tests/governance/
```

---

## 🏛️ Architecture & Governance Core

Vialactée is strictly governed by **The 9 Untouchable Golden Axioms (Tier 0)**:
1. **[AXIOM-01: Real-Time Frame Budget](./docs/axioms/AXIOM-01_FRAME_BUDGET.md)**: 30.0 FPS target, $\le 23.5\text{ ms}$ total compute budget per frame on Pi 4B (display loop $\le 16.5\text{ ms}$, alert at $20.0\text{ ms}$), 60 Hz audio ODF sampling.
2. **[AXIOM-02: Zero Dynamic Heap Allocations](./docs/axioms/AXIOM-02_ZERO_ALLOCATION.md)**: 0 heap allocations inside the render hot loop; decoupled WebSocket telemetry.
3. **[AXIOM-03: Physical Chandelier Geometry](./docs/axioms/AXIOM-03_HARDWARE_GEOMETRY.md)**: any chandelier described in its file, wired either way; LED 0 is the lowest or the leftmost one.
4. **[AXIOM-04: Network Transport Protocols](./docs/axioms/AXIOM-04_NETWORK_PROTOCOLS.md)**: UDP datagrams $\le 1,202\text{ B}$ (safe from MTU fragmentation); $\le 10\text{ Hz}$ telemetry.
5. **[AXIOM-05: Predictive Lookahead Sync](./docs/axioms/AXIOM-05_LOOKAHEAD_SYNC.md)**: $< 50\text{ ms}$ perceptual sync. Live sound is the default: no delay, beats predicted ahead; the 5 s look-ahead ($T_{\text{speaker}}$ back-projection) is an option.
6. **[AXIOM-06: Perceptual Invariance & Real-Beat Gating](./docs/axioms/AXIOM-06_PERCEPTUAL_RHYTHM.md)**: Graceful volume decay on low confidence; strobes gated by `is_real_beat`.
7. **[AXIOM-07: Code Governance & 500-Line Ratchet](./docs/axioms/AXIOM-07_CODE_GOVERNANCE.md)**: 500-line cap on production files; grandfathered files only shrink.
8. **[AXIOM-08: Clean-Room Zero-Regression Gate](./docs/axioms/AXIOM-08_RESEARCH_REGRESSION.md)**: Immutable benchmark ground truth; zero regression gate on beat models.
9. **[AXIOM-09: Scoped DSP Math Invariance](./docs/axioms/AXIOM-09_PLATFORM_AGNOSTIC_DSP.md)**: Pure math across Windows, Pi, MP3, and mic; hardware branches isolated to `hardware/`.

---

## 📖 Central Documentation

All documentation is hierarchically classified into the [5-Tier Documentation Authority Matrix](./docs/README.md):
- **[Documentation Portal](./docs/README.md)**: Central table of contents & task-based navigation map.
- **[System Architecture Blueprints](./docs/architecture/system_overview.md)**: Deep dive into the audio pipeline, rhythm tracker, transition service, and hardware abstraction.
- **[Reference Catalogs & Schemas](./docs/reference/modes_catalog.md)**: Complete catalog of the 18 active mounted visual modes, the list of the 20 Global Modes, configuration schemas, and coordinate matrices.
- **[Operational Manuals](./docs/manuals/mode_authoring_guide.md)**: Step-by-step guides for authoring modes, Raspberry Pi deployment, developer tools, Light Guard, and the chandelier drawing.
- **[AI Agent Onboarding](./.agents/AGENT.md)**: Primary router for AI agents working in this repository.
