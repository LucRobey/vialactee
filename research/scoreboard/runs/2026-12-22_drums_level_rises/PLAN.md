# Plan of run `2026-12-22_drums_level_rises`

Target: `drums_level`, and `drums_present` as an exploration. Idea from the work list: M33.

Before this run, as truth work and not as part of it: the level of the drum stem of the second separation tool was added to
the truth (`stem_drums_db_2`, `drums_agree`), and the scoreboard grades `drums_level` as checked where the two agree, by the
rule already used for `kick_level`. Nothing else in the truth changed. `drums_present` still rests on one tool.

## What will change
A candidate `DrumsLevelAudioAnalyzer` fills two empty slots. `drums_level`: the energy of the sudden rises of the 32
bands, low bands counting more, held and falling at a fixed speed. `drums_present`: the mean of that level over the last 2 s is above a threshold.

## What result is expected
`drums_level` 74 to 75 on the open songs (replay `tune.py`), against 62 for the best existing signal, `beat_strength`.
`drums_present` about 75 where the two tools agree, less on the scoreboard, which counts all the truth.

## How I will know it failed
`drums_level` under 66 on the open songs, or any other signal moving. `drums_present` cannot be proposed whatever it scores: its truth is one tool's.

## What it could break
Nothing it computes is read by the analyzer.
