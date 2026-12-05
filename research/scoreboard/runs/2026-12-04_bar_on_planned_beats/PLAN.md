# Plan of run `2026-12-04_bar_on_planned_beats`

Target: `bar_position`. Idea from the work list: M19.

## What will change
`research/experiments/models/BarCount8AudioAnalyzer.py`, production plus a second count inside the `bar_position` counter: it spans 8 of our beats per bar (each position held over two beats), fed with the same evidence. It is shown while the tempo the analyzer reports (halved by the tempo judge) is 0.4 to 0.6 of the rate of the beats played, i.e. while our beats run at double speed. Nothing else changes.

## What result is expected
About 65 on the open tracks (production 57.7): the offline replay of `tune_bar8.py` gives 67.2 against 59.7 for production's rule, almost all from Sucker for Pain (26 -> 89) and Come Together (42 -> 52). Looked at first: on the planned beats the best count per 16 beats would score 97 to 100 on 8 of the 10 songs; tuning the weights of the existing counter moves it under a point; the evidence alone gives 70.4 on the truth's own beats.

## How I will know it failed
Under 60 on the open tracks, or under production's 62.0 on the check tracks, or a failed gate.

## What it could break
Only `bar_position`. It costs Message In A Bottle (67 -> 59 offline), where the judge wrongly halves a fast song part of the time; Piece of My Heart, also halved, is near chance either way (8 -> 19).
