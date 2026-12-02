# Plan of run `2026-12-01_kick_present_strict`

Target: `kick_present`. Idea from the work list: M05.

## What will change
A new candidate, `research/experiments/models/KickPresentStrictAudioAnalyzer.py`, subclass of the main analyzer.
It rewrites only the `kick_present` slot, from the same kick times production finds: the kick is "present" when
at least 3 kicks fall in the 3 s before the instant and at least 3 in the 3 s after it (production asks for one
in the 2 s before and one in the 2 s after). The `kick` slot itself is not touched.

## What result is expected
About 86 on the open tracks (production 81 on the nine open tracks graded on checked truth). Looked at first, by
replaying the rule on production's recorded kicks (`tune_kick_present.py`): the false kicks that keep production on
come at about 0.6 a second, the real kick passages at 1.2 to 2.4 a second, and their strength does not tell them
apart (both near the top of the recent peaks). The replay gives 87.3, on a wide plateau (86 to 88 for many
neighbouring settings), so the result should not depend on the exact numbers.

## How I will know it failed
Dropped if it stays under 85 on the open tracks (under 4 points of gain), or if it falls by more than 4 points
from the open to the check tracks.

## What it could break
Nothing else is expected to move: `kick_present` is computed after everything else and no other slot reads it
inside the analyzer. The gate will confirm. The signal's edges will move: it will switch off about 1 s earlier at
the end of a kick passage and on about 1 s later at its start, because it needs 3 kicks on each side.
