# 2026-12-22: music lab cycle, `breakdown` (M35)

Asked by the owner: work on other variables while `drums_present` waits for a listening.

- Truth: `research/truth/build_truth.py` now compares each breakdown with the trained drum model (`breakdown_levels`). 17 of 19 agreed (M2). No time or curve changed.
- Candidate `research/experiments/models/BreakdownAudioAnalyzer.py`: 93.1 open, 85.2 check, gate passed. Awaits the owner.
- `research/analyzer_trials/run_openunmix.py --all` separates bass, vocals and other too, with three model files the owner approved (Zenodo record 3370489, MIT).

Report: `research/scoreboard/runs/2026-12-22_breakdown_kick_gap/FINDINGS.md`.
