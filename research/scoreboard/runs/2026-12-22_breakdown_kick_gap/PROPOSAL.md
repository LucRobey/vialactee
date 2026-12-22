# Proposal to the owner: `breakdown` (run `2026-12-22_breakdown_kick_gap`, 2026-12-22)

## What is proposed
Fill the empty slot `breakdown`: true while the kick has left and the music goes on. A mode could go calm there and be ready for the return.

## Results (0 to 100, 50 is a coin toss)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `breakdown` | - | 93.1 | 85.2 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should `breakdown` go into the main analyser?

## What this result does not tell you
- "`kick_present` is off" scores about the same on the check songs (85.9). The gain is fewer false alarms: 5.0% of a song against 8.0%.
- It misses the breakdown of Pumped Up Kicks, where the analyzer hears kicks that the drum track does not have.
- It also turns on at the end of a song, after the last kick.
- It uses the 5 s look-ahead. Without it, a replay on the open songs gives 82 instead of 92.
- It was not tested with a microphone or on the Raspberry Pi, and nobody has seen it drive a light.
