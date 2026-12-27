# 2026-12-27: music lab cycle, `hat` (M41)

> **Agent / Model:** Claude  
> **Status:** COMPLETED, proposed to the owner  
> **Commits:** none yet

- Truth: DrumSep's metal part is the second tool for the hi-hat: `metal_hits` in `research/analyzer_trials/run_drumsep.py`, `second_hat_opinion` in `research/truth/build_truth.py`. Only the hi-hat lists of the truth files changed (and their date).
- Candidate `research/experiments/models/HatNetAudioAnalyzer.py`: the hi-hat answer of the network installed for the snare. 86.8 open, 86.1 check on the 9 songs of each set with checked truth (78.7 and 78.7 on all ten). No other signal moved.

Report: `research/scoreboard/runs/2026-12-27_hat_net/FINDINGS.md`.
