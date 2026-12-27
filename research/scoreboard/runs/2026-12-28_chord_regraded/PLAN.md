# Plan of run `chord_regraded`

Target: `chord`. Idea from the work list: M43. The plan, the learning and the trials are those of `2026-12-27_chord_net`.

## Why a second run
The scoreboard had never graded a chord. Its code read only the first instant of each song (it took the length of an empty array), so the first run got 80.0 and 100.0, which mean nothing. A checked run is frozen, so the same candidate is graded again here. The code of the candidate and its weights did not change between the two.

## What will change
Only the grading: `research/scoreboard/scoreboard.py`, held by `research/tests/test_chord_grading.py`.

## What result is expected
`facts.py` of the first run, which reads the same recordings with its own code, gives 91.8 on the open songs and 87.9 on the check songs.

## How I will know it failed
As planned in the first run: under 65% on the check songs, or less than 8 points over the simple matching.

## What it could break
Nothing.
