# Plan of run `2026-12-01_kick_present_hold`

Target: `kick_present`. Idea from the work list: M13.

## What will change
A new candidate, `research/experiments/models/KickPresentHoldAudioAnalyzer.py`, subclass of the main analyzer. It
rewrites only the `kick_present` slot, from production's own kick times: production's answer is kept, except in a
stretch where no "dense" moment has been seen yet (5 kicks in the 4 s before and 5 in the 4 s after). Live, the
stretch is switched on 0.5 s before its first dense moment and stays on until production lets it go. The `kick` slot
is not touched.

## What result is expected
About 88 on the open tracks (production 81). Offline replay on production's recorded kicks (`tune_hold.py`): 89.9,
inside a plateau of 89 to 90 for densities of 1.1 to 1.4 kicks a second and a lead of 0 to 0.5 s, with production's
"right while on" nearly kept (94% against 98%) and edges near 0 s (the previous run's rule was 0.95 s early). The
previous run (`2026-12-01_kick_present_strict`) showed that a gain on the open tracks may not carry to the check
tracks, where production is already at 89.

## How I will know it failed
Dropped if under 86 on the open tracks, or if the check tracks gain less than 2 points over production (89.1).

## What it could break
Nothing else: `kick_present` is written after everything else and no other slot reads it inside the analyzer. The
gate will confirm.
