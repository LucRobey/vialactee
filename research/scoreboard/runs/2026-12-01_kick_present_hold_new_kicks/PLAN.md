# Plan of run `2026-12-01_kick_present_hold_new_kicks`

Target: `kick_present`. Idea from the work list: M13 (third pass), asked by the owner ("let's just do some tests")
after approving the kick decay test.

## What will change
A new candidate, `research/experiments/models/KickPresentHold2AudioAnalyzer.py`: the rule of run
`2026-12-01_kick_present_hold` (production's kick stretches kept only once their kicks get dense), on today's
production kicks (the decay test is promoted), with settings re-chosen: 4 kicks in the 4 s before and 4 in the 4 s
after, the stretch switched on 1 s before its first dense moment. Only `kick_present` changes.

## What result is expected
About 94 on the open tracks. Offline replay on the new production recordings and the corrected truth of Message In A
Bottle (`runs/2026-12-01_kick_present_hold/tune_hold.py sweep2`): production 92.4, this rule 94.4 (93.6 to 94.4 for
neighbouring settings). Production is 91.6 on the check tracks; there is little left to win there.

## How I will know it failed
Dropped if under 93.5 on the open tracks, or if the check tracks gain less than 1 point over production.

## What it could break
Nothing else: `kick_present` is written last and nothing inside the analyzer reads it. The gate will confirm.
