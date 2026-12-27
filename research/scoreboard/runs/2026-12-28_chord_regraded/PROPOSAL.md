# Proposal to the owner: `chord` (run `2026-12-28_chord_regraded`, 2026-12-28)

## What is proposed
Fill `chord` in the main analyser: the name of the chord playing, such as "G#" or "G#:min", or "N" for none. No light mode reads it yet, so no light changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `chord` | - | 87.0 | 87.9 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should `chord` go into the main analyser, on the branch `january`?

## What this result does not tell you
- Only the moments where two tools agree count, 66% of the check songs. Against one tool alone: 79.
- Without the look-ahead each change comes 0.3 s late, and the score is 77.
- The chord changes every 2 s on average: a light should slide between colours.
- Nobody has checked the chords by ear, and nobody has seen them drive a light.
