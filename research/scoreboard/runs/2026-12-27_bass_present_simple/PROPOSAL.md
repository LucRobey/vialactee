# Proposal to the owner: `bass_present` (run `2026-12-27_bass_present_simple`, 2026-12-27)

## What is proposed
Fill `bass_present` in the main analyser: is a bass line playing, yes or no. It is read from `bass_level`, which the analyser already computes. No light mode reads it yet, so no light changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not tuned on |
|---|---|---|---|
| `bass_present` | - | 80.8 | 87.3 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should `bass_present` go into the main analyser, on the branch `january`?

## What this result does not tell you
- A low guitar or keyboard passes for a bass: on the check songs it says "bass" 21% of the time when there is none, 78% in Stayin' Alive.
- Without the look-ahead it is about 0.3 s late and says "bass" wrongly 25% of the time.
- Nobody has checked by ear what the two tools call "no bass", and nobody has seen it drive a light.
