# Proposal to the owner: `bar_position` with live sound (run `2026-12-29_bar_position_live`, 2026-12-29)

## What is proposed
Let a beat wait until it can be measured, in `music/BarPositionSignal.py`. With the look-ahead nothing changes.

## Results (share of the beats with the right number)

| | Today | Candidate |
|---|---|---|
| live sound, 10 songs tuned on | 25.1 | 74.1 |
| live sound, 10 songs not looked at | 25.0 | 78.2 |
| with 5 s of look-ahead, not looked at | 84.0 | 84.0 |

## What I ask you
Should it go into the main analyser, on the branch `january`?

## What this result does not tell you
- Piece of My Heart (25%) and Genesis (38% live) stay wrong.
- After the music starts, the count needs a few bars before it can be trusted.
