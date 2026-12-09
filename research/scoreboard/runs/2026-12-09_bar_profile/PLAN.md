# Plan of run `2026-12-09_bar_profile`

Target: `bar_position`. Idea from the work list: M28.

Written after the offline study on the open songs (scripts of this folder), before any candidate and any grade.

## What will change
The idea as written (a measured bar profile per instrument as a matched filter) loses offline: 54 to 62 against 69 for
production's hand-set rule, each song scored with weights learned on the nine others. What is left of it is its "chord
change" part. Candidate `ChordBarAudioAnalyzer`: production's bar counter, unchanged, with one more clue for beat 1 over
beat 3 (how much the 12 notes change between the two beats before and the two beats after, weight 0.2) and the kick
clue at 0.5 instead of 0.3.

## What result is expected
About +2 on the open songs (replay 69.1 -> 71.6), mostly You Know I'm No Good and Message In A Bottle; Plastic People
may lose a few points. On the check songs +1 at best: choosing the best of 144 settings on nine songs and scoring it on
the tenth gives 66.3, under production, so the fine tuning means nothing. This setting sits in the middle of a flat area.

## How I will know it failed
Open gain under 1 point, or check gain under 1 point, or the gate fails: dropped.

## What it could break
Only `bar_position` is written. No other signal reads it.

## Changed before the first grade
The candidate's own code replayed exactly (`exact.py`) gives 71.1 with the chord clue alone and 70.6 with the heavier
kick as well (production 67.6): the kick stays at production's 0.3, so the candidate is one clue, nothing else.
