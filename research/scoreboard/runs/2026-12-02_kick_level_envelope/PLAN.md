# Plan of run `2026-12-02_kick_level_envelope`

Target: `kick_level`. Idea from the work list: M06 (the owner wants it; its truth is checked since 2026-12-01 where
two drum separations agree).

## What will change
A new candidate, `research/experiments/models/KickLevelAudioAnalyzer.py`, subclass of the main analyzer, fills the
empty slot `kick_level` (0 to 1) at speaker time from two things measured on the three lowest bands: how far their
level stands above its own bed (its lowest value within a quarter second either side), plus half of a kick envelope
(at each kick of the production finder it jumps to the low level of the hit, then falls 200 dB a second, never more
than 60 dB under the loudest recent kick). Nothing else changes.

## What result is expected
About 66 on the open tracks (the stand-in "lowest band" is 57.9 in the same replay, 61 on the scoreboard). Measured
first by replaying on the capture of the open tracks (`tune_kick_level.py`): the envelope alone 66.6, on a plateau of
65 to 67; the level above its bed alone under 49; together 68.8, and 67.9 with the scale to 0..1 used live.

## How I will know it failed
Dropped under 64 on the open tracks, or if it falls more than 5 points on the check tracks, or if it does not beat
the stand-in on the check tracks by 3 points.

## What it could break
Nothing: a new slot, written after everything else; the gate will confirm. Not verified: how it looks on a light;
the truth is graded on 18 of the 20 songs only (Sugar and Sucker for Pain: the two separations disagree).
