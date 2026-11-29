# Vialactée Benchmark & Evaluation Suite (`/research/benchmarks/`)

The `research/benchmarks/` directory houses the immutable evaluation harness for beat tracking, rhythm analysis, and structural event detection. It provides a permanent, reproducible ground truth hierarchy and standardized scorecard metrics across all model iterations.

> **Note, 2026-11-28.** This is the older beat benchmark. It still runs, and it is kept as history and for the synthetic regression check of AXIOM-08, but it is no longer how a signal is improved or how the analyzer is measured: `run_benchmark.py` scores the beat only, on a simplified audio front end (`MockAudioIngestion`) without the 5 s look-ahead of the installation. The current measure is the scoreboard of the music lab, [`research/scoreboard/`](../scoreboard/README.md), which plays the 20 tracks of the source of truth ([`research/truth/`](../truth/README.md)) through the production `Listener`. The main analyzer of the installation is `MultiBandOnsetAudioAnalyzer` since 2026-11-27. In this benchmark `--model` defaults to the legacy `AudioAnalyzer`, and the alias `--model production` still loads `DyadicMetricalAudioAnalyzer`, the main analyzer until that date.

---

## Architecture Overview

```
research/benchmarks/
├── source_of_truth.md          ← Complete architectural guide to the 3 ground truth tiers
├── ground_truth/
│   ├── synthetic/
│   │   └── generator.py        ← Tier 1: 8 exact mathematical clean-room stress tests
│   ├── synthetic_cache/        ← Tier 1: Cached WAV audio and .beats.txt ground truth
│   ├── neural/                 ← Tier 2: BeatNet CRNN + DBN ground truth (.beats, .downbeats, .meta)
│   ├── extract_neural_reference.py ← Tier 2: Neural extractor CLI for user music library
│   └── academic/
│       ├── loader.py           ← Tier 3: mirdata integration (Ballroom 698 tracks)
│       └── data/ballroom/      ← Tier 3: Downloaded annotations and metadata
├── engine/
│   ├── evaluator.py            ← 60 FPS headless simulation & mir_eval scorecard
│   └── episode_slicer.py       ← AI semantic failure episode extraction
├── run_benchmark.py            ← CLI runner with terminal scorecard output
├── compare_runs.py             ← Delta comparison tool between baseline & candidate
├── diagnose_track.py           ← Deep single-track diagnostic, comparison & spectral analysis
├── run_ablation.py             ← Automated multi-model & multi-parameter ablation matrix runner
└── plot_diagnostics.py         ← 4-tier visual diagnostic inspection plot generator
```

---

## The 3-Tier Source of Truth Hierarchy

For complete details and instructions on how to enrich each tier, see **[`source_of_truth.md`](source_of_truth.md)**.

### Tier 1: Synthetic "Clean Room" Tracks (`research/benchmarks/ground_truth/synthetic_cache/`)
Synthesized audio waveforms with exact millisecond mathematical timestamps:
1. `synthetic_click_120bpm`: Constant 120.0 BPM 4/4 metronome kick.
2. `synthetic_click_85bpm`: Slow 85.0 BPM ballad/hip-hop tempo.
3. `synthetic_click_140bpm`: Fast 140.0 BPM techno/EDM tempo.
4. `synthetic_step_tempo`: Instantaneous tempo step 120 $\to$ 140 BPM (measures re-lock latency).
5. `synthetic_breakdown_dropout`: 16 bars drums $\to$ 8 bars silence $\to$ drums return (measures coasting).
6. `synthetic_tempo_drift_accel`: Continuous linear ramp 100 $\to$ 130 BPM over 30s (measures drummer drift).
7. `synthetic_syncopated_reggae`: Kicks on downbeats, loud hats on offbeats (upbeat resistance).
8. `synthetic_polyrhythm_3_against_2`: 3-against-2 cross-rhythms (sub-harmonic trap resistance).

*Regenerate synthetic tracks:*
```bash
python -m research.benchmarks.ground_truth.synthetic.generator
```

### Tier 2: Neural Ground Truth (`research/benchmarks/ground_truth/neural/`)
Deep-learning reference extracted from the user's music library (`assets/musics/mp3_files/`) using **BeatNet 1.1.1** (CRNN + DBN) with Numba acceleration:
* Captures true acoustic transients, human microtiming, swing, and drummer tempo drift.
* Extracts synchronized downbeats (bar beginnings) to detect musical meter (4/4, 3/4 waltz, etc.).
* Produces `<track>.beats.txt`, `<track>.downbeats.txt`, and `<track>.meta.json`.

*Extract neural ground truth for new or existing songs:*
```bash
python -m research.benchmarks.ground_truth.extract_neural_reference
```

### Tier 3: Academic MIR Datasets (`research/benchmarks/ground_truth/academic/`)
* Standard international benchmarks (Ballroom with 698 tracks) loaded via `mirdata`.
* All 698 track beat annotations and index are cached locally in `research/benchmarks/ground_truth/academic/data/ballroom/`.
* Full audio WAV archive (~1.35 GB) can be downloaded on demand:
```bash
python -m research.benchmarks.ground_truth.academic.loader --dataset ballroom --download-audio
```

---

## Standardized Evaluation Metrics

Evaluated using the `mir_eval` library:
* **F1@50ms**: Harmonic mean of precision and recall within a tight 50ms tolerance window (human visual synchronization perception limit for LEDs).
* **F1@70ms**: Standard MIREX beat tracking tolerance window.
* **CMLt (Correct Metric Level Total)**: Proportion of track tracked correctly at the exact metric tempo and phase.
* **AMLt (Any Metric Level Total)**: Proportion of track tracked at acceptable metric levels (double-time, half-time, or offbeat).
* **Upbeat Gap ($AMLt - CMLt$)**: Measures phase inversion (when the tracker locks 180° out of phase on upbeats).
* **Phase Bias**: Mean timing offset $\mu_{\Delta t}$ in milliseconds (positive = lagging, negative = rushing).
* **Phase Jitter**: Timing standard deviation $\sigma_{\Delta t}$ in milliseconds (measures flywheel instability).
* **CPU Time (ms/frame)**: Execution time per frame (must remain $<16.6\text{ms}$ for 60 FPS real-time execution).

---

## CLI Usage

### Running a Benchmark
```bash
# Run on all synthetic tracks and save experiment
python -m research.benchmarks.run_benchmark --suite synthetic --save-run --name my_experiment

# Run on neural songs
python -m research.benchmarks.run_benchmark --suite neural --limit 5

# Run a specific experimental model
python -m research.benchmarks.run_benchmark --model MyNewModel --suite synthetic
```

### Comparing Two Runs
```bash
python -m research.benchmarks.compare_runs research/experiments/runs/RUN_BASELINE research/experiments/runs/RUN_CANDIDATE [--allow-regression]
```

### Deep Single-Track Diagnosis
```bash
# Deep diagnostic of a single track with spectral analysis & phase jumps:
python -m research.benchmarks.diagnose_track --track "Stayin' Alive" --model AudioAnalyzer

# Side-by-side comparison on a single track:
python -m research.benchmarks.diagnose_track --track "Nightcall" --baseline AudioAnalyzer --candidate PhaseInertiaAudioAnalyzer
```

### Automated Ablation Matrices
```bash
# Multi-model ablation isolating regression root causes:
python -m research.benchmarks.run_ablation --track "Another One Bites The Dust" --models AudioAnalyzer,PhaseInertiaAudioAnalyzer

# Parameter sweep ablation:
python -m research.benchmarks.run_ablation --track "Stayin' Alive" --model AudioAnalyzer --params high_snap_ratio=0.50,high_snap_ratio=0.35,high_snap_ratio=0.20
```

### Generating Visual Diagnostics
```bash
# Generate visual diagnostic plot for a track
python -m research.benchmarks.plot_diagnostics --track synthetic_step_tempo

# Generate diagnostic plot focused on a specific time window
python -m research.benchmarks.plot_diagnostics --track Palladium --tmin 0.0 --tmax 15.0
```
Outputs high-resolution 4-panel figures into `research/experiments/plots/`.

---

## AI Agent Pattern Mining (`failure_episodes.json`)

When `--save-run` is invoked, `research/benchmarks/engine/episode_slicer.py` scans frame telemetry and slices 5–10s anomaly windows into `research/experiments/runs/<RUN_ID>/failure_episodes.json`:
* `PHASE_INVERSION_UPBEAT`: Consecutive runs where beats are shifted by 50% of the period.
* `GHOST_BEAT_BURST`: Runs where `is_real_beat = True` during sustained dropouts or silence.
* `HIGH_PHASE_JITTER`: Periods where timing standard deviation exceeds 25ms.

AI agents read this JSON directly to pinpoint algorithmic failure modes without human intervention.
