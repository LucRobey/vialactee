# Plan of run `2026-12-22_bar_snare_without_low`

Target: `bar_position`. Idea from the work list: M31.

## What will change
`research/experiments/models/SnareBarAudioAnalyzer.py`: only the snare evidence of the bar counter. A low hit at the same
beat is taken off it (a kick with a hat is not a snare), and it is softly limited to 1.5, so one very loud hit cannot
outweigh several beats. The count, its memory, and the other clues are production's.

## What result is expected
74.8 against 72.8 on the open songs (exact replay, `sweep2.py`). Roadgame 66 -> 80 is most of it; the nine other songs
gain 0.6 on average. Without the look-ahead 73.0 against 71.6. Choosing the setting on nine songs and scoring the tenth
gives 73.6. The kept setting (1, 1.5) is the middle of a flat area (74.5 to 75.0), not its top.

## How I will know it failed
Less than +0.5 over production on the check songs (82.4): dropped.

## What it could break
Only `bar_position` changes. The gate watches the other signals, which should stay equal.
