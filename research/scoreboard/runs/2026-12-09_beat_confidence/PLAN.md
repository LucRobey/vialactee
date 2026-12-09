# Plan of run `2026-12-09_beat_confidence`

Target: `beat`. Idea from the work list: M27.

## What will change
First, offline only (no candidate yet): for every beat production plans on the open songs, a confidence `c` = how well
the onsets around it match the measured accent profile of run `2026-12-09_accent_comb` (1 on the beat, 0.47 on the
"and", 0.10-0.15 on the sixteenths). Script `measure.py` in this folder. Only if `c` separates good beats from bad ones
does a candidate follow: a beat dropped (or moved) when its confidence is low, read on `beat`.

## What result is expected
No score is expected yet. The question is whether the beats the grader counts false (no truth beat within 50 ms) have a
lower `c` than the hits. Expected: a clear gap on the songs where our beats run on the off-beat or at the wrong period,
little gap where all beats are hits.

## How I will know it failed
The separation is measured as the chance that a random false beat has a lower `c` than a random hit (AUC, 0.5 =
no information). Under 0.70 on the open songs pooled, or a gain under 1 point of `beat` in an offline replay of the best
use (drop low-confidence beats), and the idea stops here with no candidate: archived with the numbers.

## What it could break
Nothing in this first step (offline). A candidate dropping beats would touch `beat` (and so `bar_position`, which counts
the beats) and could lose real beats: "beats found" is reported next to the score (owner: never miss a beat).
