# Experiment Ledger & Model Registry (`/research/experiments/`)

The `research/experiments/` directory is the persistent research ledger for Vialactée. It tracks all historical algorithm runs, preserves immutable scorecard results, archives telemetry tensors for AI analysis, and hosts the automated leaderboard.

> **Note, 2026-11-28.** This ledger belongs to the older beat research (2026-09 and 2026-10). It is kept as history and for the synthetic regression check of AXIOM-08. Since 2026-11-25 a signal is improved in the music lab, [`research/scoreboard/`](../scoreboard/README.md): a candidate still lives in `models/` here, but it is graded against the source of truth with `python -m research.scoreboard.cycle` (run folders in `research/scoreboard/runs/`, status in `research/scoreboard/STATUS.md`), and the owner decides. The main analyzer of the installation is `MultiBandOnsetAudioAnalyzer` since 2026-11-27; its scores are in `research/scoreboard/SCOREBOARD.md`, not in `LEADERBOARD.md`.

---

## Directory Structure

```
research/experiments/
├── LEADERBOARD.md                   ← Markdown scoreboard auto-updated on each benchmark run
├── models/                          ← Sandbox for candidate models inheriting BaseAudioAnalyzer
├── plots/                           ← Rendered visual diagnostic plots (.png)
└── runs/                            ← Versioned historical experiment packages
    └── RUN_<TIMESTAMP>_<MODEL>_<NAME>/
        ├── manifest.json            ← Git commit, model metadata, run arguments, macro summary
        ├── scorecard.json           ← Full per-track standardized MIR metrics
        ├── failure_episodes.json    ← Sliced 5-10s failure moments formatted for AI pattern mining
        └── telemetry.npz            ← Compressed frame-by-frame telemetry tensors
```

---

## Experiment Run Artifacts

Each `--save-run` execution creates an immutable directory inside `research/experiments/runs/` containing:

1. **`manifest.json`**:
   Metadata snapshot including execution timestamp, Git commit hash, model class name, benchmark suite, and macro average metrics (F1@50ms, CMLt, Jitter, CPU time).
2. **`scorecard.json`**:
   Full dictionary containing per-track evaluations (`f1_50ms`, `f1_70ms`, `cmlt`, `amlt`, `upbeat_gap`, `mean_phase_bias_ms`, `phase_jitter_ms`, `avg_frame_time_ms`).
3. **`failure_episodes.json`**:
   Structured JSON list of detected failure intervals (`PHASE_INVERSION_UPBEAT`, `GHOST_BEAT_BURST`, `HIGH_PHASE_JITTER`) with exact start/end timestamps, duration, and diagnostic summaries.
4. **`telemetry.npz`**:
   Compressed NumPy archives containing time series of `bpm`, `beat_phase`, `confidence`, `custom_flux`, and beat flags for every frame.

---

## How to Introduce a New Experimental Model

1. Create a new file in `research/experiments/models/` (e.g. `research/experiments/models/dual_judge_tracker.py`).
2. Subclass `BaseAudioAnalyzer` from `music.BaseAudioAnalyzer`:
   ```python
   from music.BaseAudioAnalyzer import BaseAudioAnalyzer
   from typing import Dict, Any

   class DualJudgeTracker(BaseAudioAnalyzer):
       def reset(self) -> None:
           ...
       def update(self, current_time: float, dt: float, fps_ratio: float) -> None:
           ...
       def capture_frame_telemetry(self) -> Dict[str, Any]:
           ...
   ```
3. Evaluate the model against the benchmark:
   ```bash
   python -m research.benchmarks.run_benchmark --model DualJudgeTracker --suite synthetic --save-run --name my_first_attempt
   ```
4. Compare against the baseline:
   ```bash
   python -m research.benchmarks.compare_runs research/experiments/runs/RUN_BASELINE research/experiments/runs/RUN_MY_ATTEMPT
   ```
5. A higher score on this benchmark is no longer enough to propose a change to `music/`: grade the candidate in the music lab (`research/scoreboard/README.md`, "A research run"). A proposal goes to the owner, who decides.
