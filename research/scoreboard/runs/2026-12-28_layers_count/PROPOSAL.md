# Proposal to the owner: `layers`, `other_present` (run `2026-12-28_layers_count`, 2026-12-28)

## What is proposed
Fill two slots of the main analyser: `other_present` (guitars, synths or keyboards are playing, yes or no) and `layers` (how many of drums, bass, voice and the others are playing, 0 to 4). No light mode reads them yet, so no light changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `layers` | - | 67.2 | 60.8 |
| `other_present` | - | 85.5 | 82.4 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should both go into the main analyser, on the branch `january`?

## What this result does not tell you
- `layers` is exactly right 60% of the time, within one 96%. Always saying the commonest number of a song: 49%.
- It changes every 2 s on average, a little more often than the music does: a light should slide.
- With live sound it is up to 0.5 s late.
- Nobody has checked by ear.
