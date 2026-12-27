# Proposal to the owner: `hat` (run `2026-12-27_hat_net`, 2026-12-27)

## What is proposed
Fill `hat` in the main analyser: a hi-hat is hit now, and how loud. It is read from the small network that already gives the snare, so the analyser does almost no extra work. No light mode reads it yet, so no light changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `hat` | - | 78.7 | 78.7 |
| the same, only the 9 songs of each set where two drum tools agree | - | 86.8 | 86.1 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should `hat` go into the main analyser, on the branch `january`?

## What this result does not tell you
- That a hit is a hi-hat, and not a ride or a crash, rests on one tool. In Sweet Child O' Mine it answers on 38% of the rides and crashes.
- Come Together and Bohemian Rhapsody have almost no hi-hat and only one tool: it scores 6 and 12 there.
- Weak songs: Roadgame (70), Sucker for Pain (75), Sugar (77), Nobody Rules the Streets (78).
- Without the look-ahead each hit comes 83 ms late, like the snare.
- Nobody has seen it drive a light.
