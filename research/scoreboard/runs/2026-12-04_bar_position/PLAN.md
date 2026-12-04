# Plan of run `2026-12-04_bar_position`

Target: `bar_position`, `beats_per_bar`. Idea from the work list: M09.

Fill this in BEFORE writing code. Keep it short.

## What will change
A candidate `research/experiments/models/BarPositionAudioAnalyzer.py` counts production's own beats (`is_beat`, unchanged)
in bars of four and fills `bar_position`. Which beat is "1" is chosen by a small four-state tracker fed at each beat with
two accents measured from the 32 bands when the audio arrives: the snare region rising (bands 8 to 31, marks beats 2 and
4) and the spectrum changing over the beat (marks 1 against 3); it looks 5 s ahead at the beats the flywheel predicts.
`beats_per_bar` stays empty: every one of the 20 truth songs is in 4/4, so nothing here can measure it (a constant 4
would score 100 and mean nothing; left to the owner).

## What result is expected
About 50 on the open tracks (the offline replay, `tune_bar.py`, gives 50.8; chance is 25). Fed with the truth's own
beats the same rule gives 69, so most of what is lost comes from production's beats: they slip in the count, and run at
double speed on Come Together and Sucker for Pain (about 26 to 40 there).

## How I will know it failed
Under 40 on the open tracks, or a check score more than 10 points under the open score.

## What it could break
Nothing it computes is read back by the analyzer: it only reads `is_beat`, `speaker_phase`, `bpm`, `dE` and the band
levels after `super()`. The gate should show every other signal unchanged; it costs a few small array operations per
beat (Raspberry Pi cost not measured).
