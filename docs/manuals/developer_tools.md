# Developer Tools & Offline Studios Guide

> **Location:** `docs/manuals/developer_tools.md` (Tier 2 Operational Manual)  
> **Source Directory:** [`tools/`](../../tools/), [`hardware/Fake_leds.py`](../../hardware/Fake_leds.py), [`research/benchmarks/`](../../research/benchmarks/)  
> **Target Audience:** Developers, DSP Researchers, and Visual Mode Designers

This manual covers the offline graphical workbenches, interactive studios, and simulation tools available in Vialactée. Both studios in `tools/` run completely standalone on Windows, macOS, or Linux — no ESP32, no Raspberry Pi, and no web server required.

### The style network (optional)
`python tools/get_style_network.py` puts the 18 MB network of [`music/StyleSignal.py`](../../music/StyleSignal.py) in `~/.vialactee`, once per computer (CC BY-NC-SA 4.0, not in Git). Without it `listener.signals.style` stays `None` and nothing else changes.

### The pictures of the effects (`tools/make_films.py`)
`python tools/make_films.py` plays each effect and each transition for a moment and writes the small pictures of the page Create in `app/films/`. Run it again after adding or changing one.

### Development & Benchmark Dependencies (`requirements-dev.txt`)
Core runtime dependencies live in [`requirements.txt`](../../requirements.txt). Offline real-audio resampling (`48 kHz -> 44.1 kHz` in `tools/choreography_probe.py`) and academic MIR benchmark suites (`research/benchmarks/`) use `scipy` and `mir_eval`, declared in [`requirements-dev.txt`](../../requirements-dev.txt):
```bash
pip install -r requirements-dev.txt
```
Standard unit and governance tests (`pytest -q`) run in a clean environment without `mir_eval`; [`tests/conftest.py`](../../tests/conftest.py) skips heavy `@pytest.mark.benchmark` modules unless `-m benchmark` is explicitly passed. Always invoke `python` and `pytest` via the project virtual environment interpreter (`.venv\Scripts\python.exe -m pytest -q` on Windows or `.venv/bin/python -m pytest -q` on Linux/macOS) so `numpy`, `scipy`, and `soundfile` resolve from `.venv`.

---

## 1. The Pygame Visualizer (`Fake_leds.py`)

When running `Main.py` on a PC (`"HARDWARE_MODE": "simulation"` or `"auto"`), the system spawns `hardware/Fake_ESP32.py`, which renders into `hardware/Fake_leds.py`.
- **Dynamic Topology:** Automatically scales and renders all active chandelier segments according to `config/segments_*.json`.
- **Audio HUD:** When `"show_music_analyser_panel": true`, overlays real-time FFT bands, spectral flux, instant volume, BPM estimates (the analyzer's own tempo, before the halving of `music/TempoOctaveJudge.py`, so it can read double what modes get as `listener.bpm`), and flywheel beat indicators on top of the chandelier display.

---

## 2. Mode Studio (`tools/mode_studio.py`)

A hot-reloading visual laboratory for creating, tuning, and debugging light modes in [`modes/`](../../modes/).

### 2.1 Usage & CLI Flags

```bash
# Launch with Palladium.mp3 (else the first MP3 of assets/musics/mp3_files/), the first mode of modes/, and 16 visual FFT bands (production default)
python tools/mode_studio.py

# Launch a specific song (a path) and mode (substring of the module name)
python tools/mode_studio.py --song "assets/musics/mp3_files/Palladium.mp3" --mode "shockwave"

# Custom LED count, 8-band legacy spectrum, + explicit analyzer model
python tools/mode_studio.py -m "chaser" --leds 120 --bands 8 --model DyadicMetricalAudioAnalyzer
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--song`, `-s` | `Palladium.mp3` in `assets/musics/mp3_files/`, else the first MP3 there | Path to an MP3 of `assets/musics/mp3_files/` (absolute, or relative to the repository root). |
| `--mode`, `-m` | First mode file of `modes/` in alphabetical order | Substring of the mode's module name, underscores included (e.g. `"shockwave"`, `"chaser"`, `"band_vu"`). |
| `--leds`, `-l` | `80` | Number of simulated LEDs on the virtual strip. |
| `--bands`, `-b` | `16` (`{8, 16}`) | Visual FFT band count (`listener.nb_of_fft_band`) exposed to modes (`asserved_fft_band` and coarse Mel `band_flux`). Defaults to `16` to match `Main.py` production (`8` is the former count, kept for comparison); the beat tracker always uses its internal 32-band log-Mel filterbank (`[visual FFT 16 · analyzer 32]`). |
| `--lookahead` | `0` | Seconds the analyzer hears before the speakers: `0` is live sound, as on the installation; `5` is the option of the preset `spotify`. Music Studio has it too. |
| `--model` | `MultiBandOnsetAudioAnalyzer` | Audio analyzer model, chosen at launch: `MultiBandOnsetAudioAnalyzer` (the main analyzer of the installation since 2026-11-27; `production` and `default` are other names for it), `DyadicMetricalAudioAnalyzer` (the same plus half-beats, the main analyzer until then), `AudioAnalyzer` (also `baseline`), or the class name of a research model in `research/experiments/models/`. |

### 2.2 HUD Layout (`1480 × 940`)

- **Header (`54 px`):** Current mode name, orientation badge (`HORIZONTAL` / `VERTICAL`), song title, the analyzer model's name (set with `--model`; it cannot be changed while the studio runs), `[visual FFT 16 · analyzer 32]` band badge, `Sens`, `Sync` offset (`ms`), and per-frame `mode.update()` execution time in `ms` (color-coded against the **AXIOM-01** frame budget).
- **Card 0 — Virtual LED Strip (`150 px`):** Simulated glowing LEDs (`80` default) rendered in horizontal strip or vertical column layout, plus an interactive **Song Timeline Scrubber** (click anywhere to seek).
- **Card 1 — Mel Spectrum (`145 px`):** Live normalized `asserved_fft_band` bars (`16` bands by default, or `8` with `--bands 8`) with peak-hold markers and coarse Mel `band_flux` transient bars matching the exact signals fed to modes in `Main.py` ([`tools/listener_config.py`](../../tools/listener_config.py)).
- **Card 2 — Mode Settings (`145 px`):** Auto-generated interactive controls (`slider`, `toggle`, `list`) from the active mode's `get_settings_schema()`, with a **Reset Defaults** button.
- **Card 3 — Musical Context & Mood (`210 px`):**
  - **Left (`30%`):** Macro `scene` badge (`CHILL` / `GROOVE` / `BUILDUP` / `DROP_IMPACT`), `rhythm_salience`, `beat_trust`, and live `mood/` palette swatches (`mood_colors[0..3]` + `highlight_color`) with a clickable **Mood selector dropdown**.
  - **Center (`44%`):** **6-Second Dual Trace** of `energy` (green) and `tension` (amber) with event flags (`DROP!`, `DROP SOON`, `CUT`).
  - **Right (`26%`):** **Drop Detector / Override Tester** (`[B] Test Buildup (4s)`, `[D] Test Drop Now`, `[C] Reset CD`) and **12-Pitch Chromagram** (`C`..`B`).
- **Card 4 — Rhythm & Tempo (`150 px`):** Live BPM readout (the analyzer's own tempo, before halving; modes get `listener.bpm`, which may be half of it), **Phase Dial** ($\phi \in [0, 1)$), `REAL` vs `COAST` beat flash indicators, **6-Second Beat & Onset Stream**, and **Tempo Comb Probability Curve (`60–200 BPM`)**.

### 2.3 Keyboard Shortcuts (`mode_studio.py`)

| Key | Action |
| :--- | :--- |
| `[R]` | **Hot-Reload** the current mode's `.py` file from disk (`importlib.reload`) without restarting audio |
| `[Space]` | Pause / Resume audio playback |
| `[↑]` / `[↓]` | Cycle through every mode found in `modes/` (the 18 standard modes and the 20 Global Modes) |
| `[←]` / `[→]` | Seek `-5s` / `+5s` in the active song (or click the timeline bar) |
| `[B]` / `[D]` / `[C]` | Trigger synthetic `BUILDUP` (`4s` ramp -> drop) / immediate `DROP_IMPACT` / reset drop cooldown |
| `[N]` / `[P]` | Next / Previous song in `assets/musics/mp3_files/` |
| `[1]`–`[9]` | Jump directly to song `#1`–`#9` |
| `[+]` / `[-]` | Increase / Decrease audio `sensibility` (`5`..`100`) |
| `[O]` | Cycle strip orientation override (`Auto` -> `Horizontal` -> `Vertical`) |
| `[K]` / `[L]` | Adjust audio-visual sync offset `-10 ms` / `+10 ms` (`[\]` resets to `0 ms`) |
| `[Ctrl+B]` / `[Ctrl+L]` / `[Ctrl+S]` / `[Ctrl+T]` / `[Ctrl+M]` | Toggle choreography mute channels (`beat`, `level`, `spectrum`, `transient`, `macro`) via `DriverMuteProxy`; `[Ctrl+0]` clears all mutes |
| `[Esc]` | Quit Mode Studio |

---

## 3. Music Studio (`tools/music_studio.py`)

A full-screen real-time DSP and beat-tracking inspection laboratory for [`music/`](../../music/) ([`music/AudioIngestion.py`](../../music/AudioIngestion.py), [`music/DyadicMetricalAudioAnalyzer.py`](../../music/DyadicMetricalAudioAnalyzer.py), [`music/MultiBandOnsetAudioAnalyzer.py`](../../music/MultiBandOnsetAudioAnalyzer.py), [`music/StructuralNoveltyDetector.py`](../../music/StructuralNoveltyDetector.py), [`music/MusicalContextEngine.py`](../../music/MusicalContextEngine.py), and [`music/Listener.py`](../../music/Listener.py)).

### 3.1 Usage & CLI Flags

```bash
# Launch with Palladium.mp3 (else the first MP3 of assets/musics/mp3_files/) and the default analyzer
python tools/music_studio.py

# Launch a specific song (a path) and analyzer model
python tools/music_studio.py --song "assets/musics/mp3_files/Palladium.mp3" --model DyadicMetricalAudioAnalyzer
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--song`, `-s` | `Palladium.mp3` in `assets/musics/mp3_files/`, else the first MP3 there | Path to an MP3 of `assets/musics/mp3_files/` (absolute, or relative to the repository root). |
| `--leds`, `-l` | `80` | Number of LEDs simulated inside the internal `Listener`. |
| `--model`, `-m` | `MultiBandOnsetAudioAnalyzer` | Analyzer model, chosen at launch: `MultiBandOnsetAudioAnalyzer` (the main analyzer of the installation since 2026-11-27; `production` and `default` are other names for it), `DyadicMetricalAudioAnalyzer` (the same plus half-beats, the main analyzer until then), `AudioAnalyzer` (also `baseline`), or the class name of a research model in `research/experiments/models/`. |

### 3.2 Analytical Panels (`1600 × 980`)

1. **Header & Song Scrubber:** Active song, the analyzer model's name (set with `--model`; there is no selector), live `Sens`, `Sync` offset (`ms`), `[T] Tune Params` button, and interactive seek bar.
2. **Panel 1 — 8-Band Mel Spectrum (`asserved_fft_band` & `band_flux`):** Normalized `0..1` band energy bars, peak-hold indicators, half-wave rectified spectral flux, and `GM` / `LM` / `Power` / `Flux` summary meters.
3. **Panel 2 — 12-Pitch Chromagram (`smoothed_chroma_values`):** Real-time pitch-class energy across all 12 semitones (`C` through `B`), dominant pitch readout, and harmonic color swatch.
4. **Panel 3 — Anticipation Flywheel & Phase Clock:** Polar phase radar ($\phi \in [0, 1)$), live BPM (`listener.bpm`, the tempo modes get: possibly half of the analyzer's own), `LOCKED` / `COASTING` status badge, `Confidence` & `Salience` bars, `REAL BEAT` / `COAST BEAT` / `VERSE/CHORUS` / `SONG CUT` lamps, and **Tempo Hypothesis Distribution (`60–200 BPM`)**.
5. **Panel 4 — 32-Band Log-Mel Filterbank (`mel32_bands` & `mel32_flux`):** High-resolution 32-band log-Mel spectrogram and onset flux streams feeding the 4-stream rhythm engine.
6. **Panel 5 — 4-Stream Percussive Onsets (`8s` Scrolling History):** Scrolling oscilloscope for **Kick (`30–140 Hz`)**, **Snare (`140–1.2 kHz`)**, **Hi-Hat (`3–12 kHz`)**, **Mid/Harmonic**, and fused **Combined ODF** with vertical beat markers.
7. **Panel 6 — Structural Novelty & Musical Context (`8s` Scrolling History):** Scrolling STM/LTM structural novelty trace (`asserved_novelty`), macro `scene` state, `energy` & `tension` curves, and `drop_countdown` telemetry.
8. **Live Parameter Tuner Overlay (`[T]`):** Interactive slider drawer exposing `12` live DSP & flywheel parameters (`sensibility`, `LOCK_THRESHOLD`, `COAST_THRESHOLD`, `PHASE_CORRECTION_STRENGTH`, `ONSET_SNAP_THRESHOLD`, `REAL_BEAT_FLUX_THRESHOLD`, `NOVELTY_VERSE_CHORUS_THRESHOLD`, `NOVELTY_SONG_CHANGE_THRESHOLD`, `STREAM_WEIGHT_KICK`, `STREAM_WEIGHT_SNARE`, `STREAM_WEIGHT_HAT`, `STREAM_WEIGHT_MID`) with `[D]` Reset Defaults.

### 3.3 Keyboard Shortcuts (`music_studio.py`)

| Key | Action |
| :--- | :--- |
| `[Space]` | Pause / Resume audio playback |
| `[←]` / `[→]` | Seek `-5s` / `+5s` in the active song (or click the timeline bar) |
| `[N]` / `[P]` | Next / Previous song in `assets/musics/mp3_files/` |
| `[1]`–`[9]` | Jump directly to song `#1`–`#9` |
| `[T]` | Toggle Live Parameter Tuner overlay (`[D]` inside tuner resets defaults) |
| `[+]` / `[-]` | Increase / Decrease audio `sensibility` (`5`..`100`) |
| `[K]` / `[L]` | Adjust audio-visual sync offset `-10 ms` / `+10 ms` (`[\]` resets to `0 ms`) |
| `[Esc]` | Close tuner overlay or quit Music Studio |

---

## 4. Benchmark Runner (`research/benchmarks/run_benchmark.py`)

> **Note (2026-11-28):** this benchmark is the older research process. It is kept as history and for the synthetic regression check of AXIOM-08 (`--suite synthetic`). A signal of the analyzer is now improved and measured in the research labs, see section 4.1.

Runs the older beat benchmark across test audio tracks (requires `pip install -r requirements-dev.txt`):
- **Usage:**
  ```bash
  python research/benchmarks/run_benchmark.py
  # Or via pytest marker:
  pytest -m benchmark
  ```
- **Verification:**
  - Computes `F1@50ms`, `F1@70ms`, `CMLt`, `AMLt`, phase jitter, and average frame time.
  - Its synthetic suite is the safety net of **AXIOM-08** (section 4, "The old way"): no loss of F1@50ms there when the beat or tempo code changes.

### 4.1 Research Lab Tools (`research/`)

The two research labs have their own tools and their own manuals; this page only says where they are. They run from the repository root with the lab environment, `research/analyzer_trials/.venv/Scripts/python.exe` (`PY` below).

| Lab | What it does | Tools | Read |
| :--- | :--- | :--- | :--- |
| **Music lab** (`research/scoreboard/`) | Grades the live analyzer, signal by signal, against the source of truth (`research/truth/`, 20 tracks). Its baseline is the main analyzer. | `PY -m research.scoreboard.cycle start / grade / check / close / decide` (one research cycle), `PY -m research.scoreboard.status` (rewrites `STATUS.md`) | [`research/scoreboard/README.md`](../../research/scoreboard/README.md), [`research/scoreboard/SCOREBOARD.md`](../../research/scoreboard/SCOREBOARD.md) (the current measure) |
| **Choreography lab** (`research/choreography/`) | Draws a lab mode on standard passages, profiles it, applies a gate, and queues clips for the owner to choose by eye. | `PY -m research.choreography.check_mode <Mode_name>` (the gate), `PY -m research.choreography.nominate <Mode_name>` (the owner's queue), `PY -m research.choreography.status` | [`research/choreography/README.md`](../../research/choreography/README.md) |
| **Shared** | What a lab agent may change, and what waits for the owner. | `python -m research.guard snapshot <lab>` then `check <lab>` (`<lab>` is `music` or `choreography`), `python -m research.inbox` (rewrites `research/INBOX.md`) | [`research/README.md`](../../research/README.md) |

The procedures are the skills [`vialactee-researcher`](../../.agents/skills/vialactee-researcher/SKILL.md), [`vialactee-choreographer`](../../.agents/skills/vialactee-choreographer/SKILL.md) and [`vialactee-research-manager`](../../.agents/skills/vialactee-research-manager/SKILL.md).

---

## 5. Choreography Stimulus Matrix & Real-Audio Probe (`tools/choreography_matrix.py`, `tools/choreography_probe.py`)

Evaluates the 18 standard modes (`standard_modes`) of [`config/modes.json`](../../config/modes.json) against either a deterministic synthetic music stimulus (`tools/choreography_matrix.py`) or offline real audio through the production `Listener` and `Mood` service ([`tools/choreography_probe.py`](../../tools/choreography_probe.py)) under selective driver mutes ([`utils/driver_mute.py`](../../utils/driver_mute.py)) to verify **Law 1: Always Alive Without the Flywheel** and **Law 7: One Lead Timescale** ([`docs/contracts/mode_contract.md`](../contracts/mode_contract.md#7-one-lead-timescale-choreographic-clarity)).

### 5.1 Usage & CLI Flags

```bash
# Run the 13 x 4 choreography matrix across all 3 synthetic lock profiles at 16 bands (the default)
python -m tools.choreography_matrix

# Run a single synthetic profile (high_lock, groove_lock, or loose_lock)
python -m tools.choreography_matrix --profile groove_lock

# Run diagnostic evaluation at 8 FFT bands (the former count)
python -m tools.choreography_matrix --bands 8 --profile high_lock

# Probe all 18 modes offline on a real audio file (45s window starting at 25s)
python -m tools.choreography_matrix --track "assets/musics/mp3_files/Another One Bites The Dust - Remastered 2011.mp3" --start 25 --duration 45
```

Both the CLI report and the CI governance suites ([`tests/governance/test_mode_choreography.py`](../../tests/governance/test_mode_choreography.py) and [`tests/governance/test_mode_choreography_profiles.py`](../../tests/governance/test_mode_choreography_profiles.py)) share a single synthetic configuration (`MATRIX_CONFIG = {"num_leds": 40, "warmup_frames": 30, "eval_frames": 120}`).

### 5.2 Synthetic Rhythm-Lock Profiles (`SYNTHETIC_PROFILES`) & Beat-Mute `Δlock`

Real songs span different flywheel confidence regimes. `tools/choreography_matrix.py` (`SYNTHETIC_CLIP_VERSION = "2"`) defines three synthetic profiles:

| Profile | `beat_trust` | `salience` | `is_locked` | `Mode.rhythm_lock` | What It Tests |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `high_lock` | `0.90` | `0.85` | `True` | `0.82` | Crisp percussive lock; `|Δlock| <= 0.10` under all mutes. Enforces Law 7 (`f = 0.30`, `g = 0.65`, strict `LEAD` dominance). |
| `groove_lock` | `0.68` | `0.55` | `True` | `0.50` | Typical groove/funk lock (`Another One Bites The Dust`, `Boogie Wonderland`). Enforces all 3 Law 7 assertions on `CONFORMING_MODES_PHASE_4A`. |
| `loose_lock` | `0.38` | `0.45` | `False` | `0.25` | Unlocked / jazz / brass-swell regime (`Django`, `Feeling Good`). Enforces **Law 1**: every mode must stay alive (`R_std(full) > 1.0` and `R_std(full) >= 0.20 * R_std(high_lock)`). |

**Beat-mute `Δlock` (`LOCK_CONFOUNDED`) behavior:** Muting `beat` in `DriverMuteProxy` sets `beat_trust = 1.0` and `is_locked = True` while freezing `beat_phase` and `beat_count` so beat-led modes stay on their rhythmic branch instead of switching to their Law 1 fallback. When unmuted `beat_trust` is below `0.85` (`groove_lock` or `loose_lock`), muting `beat` increases `Mode.rhythm_lock` by `|Δlock| > 0.10` (`LOCK_CONFOUND_TOLERANCE = 0.10`), which is recorded in `result["delta_lock"]["beat"]` and `result["lock_confounded_drivers"]`.

### 5.3 Matrix Columns & Metrics

| Column | Definition |
| :--- | :--- |
| `Lead` / `Sec` | The mode's declared `LEAD` and `SECONDARY` driver from `DRIVERS = ("beat", "level", "spectrum", "transient")` in [`utils/choreography.py`](../../utils/choreography.py). |
| `R_std(full)` | Mean per-LED temporal standard deviation across the evaluation window with all channels active (amplitude budget metric). |
| `R_std(-lead)` | `R_std` when only the mode's declared `LEAD` driver is muted. |
| `R_std(-sec)` | `R_std` when only the mode's declared `SECONDARY` driver is muted (`== R_std(full)` when `SECONDARY == ()`). |
| `R_std(-all)` | `R_std` when all 5 mute channels (`beat`, `level`, `spectrum`, `transient`, `macro`) are muted simultaneously (captures constant non-audio drift). |
| `d(lead)` / `d(sec)` | Ablation drop `R_std(full) - R_std(-lead)` and `R_std(full) - R_std(-sec)`. |
| `R_diff` | Mean per-LED frame-to-frame absolute delta under `full` (velocity / busyness indicator). |
| `d(beat..transient)` | Second table showing single-driver ablation `R_std(full) - R_std(-d)` for each of the 4 drivers. |

### 5.4 Calibrated Thresholds (`f`, `g`), `CONFORMING_MODES_PHASE_4A`, & Recalibration

In [`tests/governance/test_mode_choreography.py`](../../tests/governance/test_mode_choreography.py) and [`tests/governance/test_mode_choreography_profiles.py`](../../tests/governance/test_mode_choreography_profiles.py), every mode listed in `CONFORMING_MODES_PHASE_4A` must satisfy three hard assertions on the locked profiles (`high_lock`, `groove_lock`) at 16 bands (`DEFAULT_NB_BANDS`):
1. **Lead dominance:** `d(lead)` is strictly the largest single-driver ablation among `{beat, level, spectrum, transient}`.
2. **Lead audio-budget fraction (`f = 0.30`):** `d(lead) >= f * (R_std(full) - R_std(-all))`. Subtracting `R_std(-all)` cancels constant non-audio animation drift so `f` measures the lead driver's share of **audio-driven variance**.
3. **Secondary retention (`g = 0.65`):** When `SECONDARY` is declared, `R_std(-sec) >= g * R_std(full)`, ensuring that muting the secondary driver alone leaves at least 65% of the full amplitude budget intact.

Modes not yet in `CONFORMING_MODES_PHASE_4A` are pre-redesign modes tracked diagnostically until their redesign batches land.

**How to recalibrate:** `CALIBRATED_FOR` in `test_mode_choreography.py` locks `(SYNTHETIC_CLIP_VERSION, DEFAULT_NB_BANDS, PROFILE_NAMES, MATRIX_CONFIG)`. If you intentionally modify the synthetic stimulus clip (`step_synthetic_music`), default band count, profiles, or `MATRIX_CONFIG`:
1. Increment `SYNTHETIC_CLIP_VERSION` in `tools/choreography_matrix.py`.
2. Run `python -m tools.choreography_matrix` (with `PYTHONHASHSEED=0`), inspect the `18 x 4` tables across all 3 profiles, and verify `CALIBRATED_LEAD_FRACTION_F` and `CALIBRATED_SEC_RETAINED_G` across all modes in `CONFORMING_MODES_PHASE_4A`.
3. Update `CALIBRATED_FOR` (and `f` / `g` if required) in `tests/governance/test_mode_choreography.py`.

## 8. Git Locks (`tools/locks.py`)

Checks that Git runs by itself, on every computer where they are on. They never touch the show: it uses no Git command.

| When | What is refused | Time |
|:---|:---|:---|
| Commit | On `january` or `main`; broken syntax or an unknown name in the Python files of the commit | 1 or 2 s |
| Push | To `january` or `main`; a branch without a `work_history/` entry; a failing test, except those marked `speed` | 3 to 5 min, or about 15 s when only documents changed |
| Any command, in Claude Code only | Merging a pull request, a forced push, `reset --hard`, `clean -f`, `branch -D`, skipping the locks | none |

- **On, in one copy and its worktrees:** `git config core.hooksPath .githooks`. **Off:** `git config --unset core.hooksPath`.
- `python tools/locks.py` runs the tests of the push lock now. The next push of the same content is then quick.
- The tests need a Python with `requirements-dev.txt`: the lock uses the `.venv` of the copy, else that of the main folder.
- The commands of the third row are read by `.claude/hooks/guard.py`, which Claude Code loads from the folder where the session started.
- The locks themselves are tested in `tests/test_locks.py`.

---

## 9. Coherence Policy Helper (`tools/coherence_helper.html`)

Offline, standalone single-file editor for `config/coherence_<profile>.json` (no server, no build step: open it in Chrome or Edge).
**Open config folder...** reads `modes.json`, `segments_*.json` and `coherence_*.json` live from disk; **Save** (Ctrl+S) writes back in place. Other browsers get read-only loading plus download.

- Tabs: zones and groupings (colour-coded groups, exact-partition checks, auto-fill by tag), rules (sentence form with multiplier / forbid verdicts), a Monte-Carlo preview of sample transitions with mode and rule statistics, and raw JSON.
- Undo / redo (Ctrl+Z / Ctrl+Y); validation errors and warnings update as you edit.
- The page mirrors the structural rules of `transitions/policy.py` only. The authoritative check, including the feasibility probe, is `python -m tools.build_coherence_helper --check <profile> [file]`.
