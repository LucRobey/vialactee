# Plan of run `2026-12-09_accent_comb`

Target: `bpm`. Idea from the work list: M26.

## What will change
`research/experiments/models/AccentCombAudioAnalyzer.py`: the main analyzer plus a second tempo search whose comb is
shaped like the music, measured on the open songs (mean onset at each 1/16 of the truth's beats; a bar-long version
was measured and replayed too). Offline replay showed that used everywhere it trades the doubled slow songs for the
truly fast ones (the trade that failed M23's check), so the candidate uses it only where it persistently disagrees
with production by more than an octave: then it reports its tempo and the planner takes it at production's speed.

## What result is expected
Offline replay on the open songs (replay.py fix): tempo right 74.2% -> 79.4% of the time, almost all from Plastic
People (41 -> 90); every other song within 1 point. Beats found unchanged except on Plastic People (up, as in M23).

## How I will know it failed
Below +1 on the open songs, any song losing more than 5 points of tempo or of beats found, or the check under
production on the check songs (89.8).

## What it could break
`beat` and `bar_position` (the planner's period while the correction holds), `no_beat`. Nothing else.
