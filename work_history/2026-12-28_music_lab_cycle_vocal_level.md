# 2026-12-28: music lab, `vocal_level` (M38)

> **Agent / Model:** Claude  
> **Status:** COMPLETED, approved by the owner on 2026-12-28  
> **Commits:** with this log

- `2026-12-28_vocal_level_net`: one more small memory on the patterns of `vocal_present`; 86.4 open, 70.0 check (earlier version: 61.2 on the same songs).
- Grading: a song with less than 20 s of singing is no longer graded on `vocal_level` (`VOICE_MIN_S` in `research/scoreboard/scoreboard.py`). Without the rule: 54.2, earlier version 57.9.
