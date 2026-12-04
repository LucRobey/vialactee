# Plan of run `2026-12-04_beat_strength`

Target: `beat_strength`. Idea from the work list: M07.

Written after looking (offline study in `tune_beat_strength.py`, open tracks only, on the band capture of run
`2026-12-01_kick_false_alarms`), before writing the candidate.

## What will change
A candidate `BeatStrengthAudioAnalyzer` (main analyzer plus the `beat_strength` slot, nothing else touched). Each
tick it sums the rise of the four lowest bands (the kick region), in dB; at speaker time it takes the largest of
those within 60 ms either side and places it under a live reference (the 95th percentile of the level heard so far,
look-ahead included, forgetting over a minute), mapped as the truth is: 20 dB under the reference reads 0, 3 dB under
reads 1. It is not held from beat to beat: it says how hard the drums hit around now, which at a beat is the beat's
strength.

## What result is expected
About 77 on the open tracks (the offline replay of this rule gives 77.1; a whole-song reference, which no live code
can have, gives 78.9). The truth comes from one drum separation (level M1), so the score is indicative only, and the
truth is at its top value on 58% to 99% of the beats of a song: the correlation rests on the few weak beats.

## How I will know it failed
Under 71 on the open tracks: production's `loudness`, read at the beats with the same 60 ms window, already scores
71.3 (67.6 without the window), so a new slot must beat it clearly. Or a check score more than about 6 points under
the open score (the spread between open tracks is large: 44 to 95).

## What it could break
Nothing it computes is read by another signal: it only fills an empty slot. The gate watches all signals anyway.
Cost: one histogram of 200 numbers updated each tick (in place), to be measured.
