# Plan of run `2026-12-22_breakdown_kick_gap`

Target: `breakdown`. Idea from the work list: M35.

Before this run, as truth work and not as part of it: each breakdown of the truth (the kick of the drum stem leaves for 6 s or
more and comes back) is now marked as agreed by two tools (M2) when the trained drum model, which listens to the whole mix, is
also without a kick stretch over 80% of it. That is the number already used for the kick stretches. 17 of the 19 pass. No time changed.

## What will change
A candidate `BreakdownAudioAnalyzer` fills the empty slot `breakdown`: true while no steady kick is heard for 4 s or more,
once a steady kick has been heard, and while the music sounds. A kick alone does not count as steady.

## What result is expected
About 92 on the six open songs that have a breakdown (replay of the recorded kicks), against 90 for "not `kick_present`".
More important, it should be wrong less often in songs without a breakdown: 7% against 21% of Genesis outside its breakdown is the size of the gain.

## How I will know it failed
Under "not `kick_present`" on the open songs, or any other signal moving.

## What it could break
Nothing it computes is read by the analyzer. It cannot know that the kick will come back: the end of a song after the last kick reads as a breakdown.
