# Proposal to the owner: `snare` (run `2026-12-25_snare_net`, 2026-12-25)

## What is proposed
Fill `snare`: a flash of the signal on each snare or clap, at its instant, with its strength. The lights would get the real "tchak" instead of guessing it from a frequency range or from one drum name per beat. It is a small network of 48 cells that reads what the analyser already computes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `snare` | - | 86.3 | 85.0 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

On the nine check songs where two tools agree on the snares: 89.6. It finds 92% of them, and 88% of what it reports is one. The label the lights use today scores 24 there.

## What I ask you
Should `snare` go into the main analyser?

## What this result does not tell you
- Nobody has seen it drive a light, and no mode reads it yet.
- Without the look-ahead each hit comes 83 ms late.
- In Palladium the two tools disagree, so its 44 means little. In Plastic People, from 4:40 to 5:00, it fires on something that neither tool calls a snare.
- The strength is close to 1 most of the time: it tells little.
- Cost on this PC: 28 microseconds a tick. Not measured on the Raspberry Pi.
