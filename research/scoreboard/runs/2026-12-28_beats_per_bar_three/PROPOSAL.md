# Proposal to the owner: `beats_per_bar` (run `2026-12-28_beats_per_bar_three`, 2026-12-28)

## What is proposed
Fill `beats_per_bar` in the main analyser: 4, or 3 when the accents repeat every three beats. No light mode reads it yet, so no light changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `beats_per_bar`, 20 songs all in four | - | 100.0 | 100.0 |
| songs in three (7): share of the time it says 3 | - | 59 | none available |
| songs in four outside the 20: share of the time it says 4 | - | 98.4 (107 songs) | 97.9 (26 songs) |

Gate: no other signal got worse.

## What I ask you
Should it go into the main analyser, on the branch `january`?

## What this result does not tell you
- All seven songs in three were used for tuning. On others it is not known.
- With live sound it says 3 only 35% of the time on them.
- It needs 24 beats, about 12 s, before it can say 3.
