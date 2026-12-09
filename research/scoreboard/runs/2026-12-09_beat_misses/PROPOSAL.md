# Proposal to the owner: `beat` (run `2026-12-09_beat_misses`, 2026-12-09)

## What is proposed
On slow songs heard at double speed, the lights play every other beat. To choose which half, the installation listens to
the hats and snares only; on Come Together that flips it to the "and" for up to 18 seconds. Listening to the hats and the
kick together keeps it on the beat.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `beat` | 94.9 | 94.5 (production 93.6) | 94.9 |

Come Together 83 -> 92. On the songs not looked at: Bohemian Rhapsody +1.9, Hotel California +0.4, Where Is My Mind -1.7,
the others unchanged. Gate: no other signal lost more than a point (`bar_position` 68.0 -> 67.6 on the open tracks).

## What I ask you
Should this rule replace the hats-only rule in `music/BeatPlanner.py`?

## What this result does not tell you
The gain is on one song, the one the fault was found on; on the songs not looked at it is a tie. The cost on the
Raspberry Pi is not measured (one small extra sum per tick). Nobody has seen it drive a light yet.
