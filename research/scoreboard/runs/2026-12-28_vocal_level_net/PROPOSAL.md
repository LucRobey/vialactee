# Proposal to the owner: `vocal_level` (run `2026-12-28_vocal_level_net`, 2026-12-28)

## What is proposed
Fill `vocal_level` in the main analyser: how loud the singer is, 0 to 1. No light mode reads it yet, so no light changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `vocal_level` | - | 86.4 | 70.0 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should `vocal_level` go into the main analyser, on the branch `january`?

## What this result does not tell you
- The five songs with almost no singing are no longer graded (rule added in this run). Without that rule: 54, against 58 for the earlier lab version.
- Where Is My Mind is poorly followed (45).
- With live sound it is 0.2 s late.
- Nobody has listened, and nobody has seen it drive a light.
