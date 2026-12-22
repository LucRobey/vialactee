# 2026-12-22: music lab cycle, `vocal_level` and a corrected `other_level` (M38, M37)

Asked by the owner: the voice first, then use it to correct `other_level`, which stays out of the main analyser until then.

- Sliding pitch alone tells a voice moment from an instrument moment 74% of the time (50 is a coin); the moving shape of the spectrum 80%; both 88%.
- Candidate `research/experiments/models/VoiceTimbreAudioAnalyzer.py`: `other_level` 68.0 open, 71.2 check (67.8 before the correction), proposed; `vocal_level` 69.0 open, 57.9 check, kept in the lab.
- Commits: none (waits for the owner).

Report: `research/scoreboard/runs/2026-12-22_voice_timbre/FINDINGS.md`.
