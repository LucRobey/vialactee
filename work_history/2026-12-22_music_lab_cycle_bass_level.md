# 2026-12-22: music lab cycle, `bass_level` (M36)

Asked by the owner: work on other variables while `drums_present` waits for a listening.

- Truth: Open-Unmix now also gives the levels of the bass, the voice and the other instruments (`stem_<family>_db_2`, `<family>_agree`; the rule of `drums_level`). No existing value or curve changed. Graded where the two tools agree (`scoreboard.AGREED_CURVES`).
- `research/analyzer_trials/compare_stems.py` compares the two tools: levels agree 63% (bass), 58% (voice), 79% (other) of the time; "is it playing" 83%, 81%, 87%; `layers` 60%.
- Candidate `research/experiments/models/BassLevelAudioAnalyzer.py`: 62.1 open, 79.7 check, gate passed. Awaits the owner.
- New work list lines: M37 `other_level`, M38 `vocal_level`.

Report: `research/scoreboard/runs/2026-12-22_bass_level_low_bands/FINDINGS.md`.
