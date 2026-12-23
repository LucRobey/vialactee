# Plan of run `2026-12-23_drums_present_kick_runs`

Target: `drums_present`. Idea from the work list: M34.

What "correct" means: the owner said in seven songs that the drums play exactly when the kick does. In the other songs only the moments count where two separation tools and the kick lane say the same. Two numbers: drums reported when there are none, drums missed.

## What will change
A new candidate `DrumsPresentAudioAnalyzer` fills the empty slot from what production already computes. Drums are on when three things hold: a kick close before and close after (each with another kick within 2 s), the drums level over 2 s above 0.15, and `no_beat` is off. The same constants must serve with the look-ahead and without it, because the owner will drop the look-ahead.

## What result is expected
From the replay on the open songs (`tune.txt`, `tune2.txt`): with the look-ahead about 4% wrongly on and 6% missed (95 out of 100). In real time about 13% and 4%, about 1 s late. `kick_present` read as it is gives 17% and 3%.

## How I will know it failed
Check songs, with the look-ahead: more than 10% wrongly on, or more than 15% missed, or no better than `kick_present` read as it is.

## What it could break
Nothing: it only writes an empty slot. The gate checks the others.

Said beforehand: while preparing the grading I printed, for the check songs too, how existing signals (`kick_present`, `drums_level` over 0.35, "neither breakdown nor no beat") do against this truth. The rule and its constants were then chosen on the open songs only, but the check is a little less blind than usual.
