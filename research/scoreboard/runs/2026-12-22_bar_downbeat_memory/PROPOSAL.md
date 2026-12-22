# Proposal to the owner: `bar_position` (run `2026-12-22_bar_downbeat_memory`, 2026-12-22)

## What is proposed
`bar_position` says which beat of the bar we are on. Today it can lose its place in a passage with unclear drums and
find it again later. The change gives it a memory of about 16 bars, so a few unclear beats no longer move the count.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `bar_position` | 81.7 | 72.8 | 82.4 |

Production on the tracks tuned on: 71.1. Of the 20 songs, 10 are better, 3 equal, 7 lower.
Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Promote it into `music/BarPositionSignal.py`? The gain is small today, but it is in the direction of dropping the
look-ahead: without it, the count goes from 68.5 to 71.6 on the tuning songs in an offline replay.

## What this result does not tell you
- On the check songs the gain (+0.7) comes from Stayin' Alive (+8.9). Where Is My Mind loses 3.7.
- The figure without look-ahead is not checked on the other ten songs, and is not a full real-time test.
- Roadgame is not fixed. Nobody has seen the change drive a light. The Raspberry Pi cost is not measured.
