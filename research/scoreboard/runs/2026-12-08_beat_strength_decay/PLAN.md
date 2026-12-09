# Plan of run `2026-12-08_beat_strength_decay`

Target: `beat_strength`. Idea from the work list: M16.

Fill this in BEFORE writing code. Keep it short.

## What will change
`research/experiments/models/DecayBeatStrengthAudioAnalyzer.py`: production's analyzer with its `beat_strength`
replaced by the same rule, except that each tick's low rise (bands 0 to 3) is weighted by how much of the low level
has died away 100 ms (6 ticks) later: a rise whose level is gone by 30% or more counts fully, a rise that holds
counts half. A drum hit dies away; a bass or guitar note holds. Map, reference and window stay production's.

## What result is expected
Offline replay on the open tracks (`tune_decay.py`, looked at before writing the candidate): 77.7 against 77.1 for
production's rule, about +0.5 point. Better on Come Together (+4), Genesis (+6), Plastic People (+2); worse on Sucker
for Pain (-2, long 808 kicks that do not die away in 100 ms) and Another One Bites The Dust (-5, a track whose truth
is nearly constant). I expect the grade to match the replay within a few tenths.

## How I will know it failed
Under 1 point over production on the check tracks (production 78.5 there), or less than production's 77.0 on the open
tracks after the grade: then the idea is dropped. Offline it is already under a point, so a drop is the likely outcome;
the check says it for sure.

## What it could break
Nothing else reads `beat_strength`'s internals: only the slot changes. The gate watches every other signal; they
should stay exactly equal.
