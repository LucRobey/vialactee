# 2026-12-27: music lab, `bass_present` (M42)

> **Agent / Model:** Claude  
> **Status:** COMPLETED, approved by the owner on 2026-12-27  
> **Commits:** with this log

- Two runs: `2026-12-27_bass_present_level` (small network, dropped: 86.2 against 86.5 for the simple rule on the check songs) and `2026-12-27_bass_present_simple` (mean of `bass_level` over 0.5 s, two thresholds: 80.8 open, 87.3 check).
- `research/analyzer_trials/bass_songs.py`: 49 songs of the folder separated by two tools, to learn from.
- Promoted: `music/BassPresentSignal.py`, called after `BassLevelSignal`, whose level it reads (`heard`). No light mode reads it.
- `scoreboard.AGREED_PRESENCE` now holds the bass: graded only where the two tools agree.
