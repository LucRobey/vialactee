# Proposal to the owner: `bar_position` (run `2026-12-04_bar_position`, 2026-12-04)

The run was first closed as archived: it had also named `beats_per_bar` as a target and left it empty on purpose,
so the check tool refused a proposal although `bar_position` passed. The owner then answered the question of
`research/OWNER_QUESTIONS.md` (2026-12-04): "we'll keep our results here; add it to our analyzer since we don't have
anything yet, we might as well have that". The run was turned into this proposal by hand (`cycle close` does not
reopen a closed run). Nothing was graded again; the check record is kept as it was.

## What is proposed
A new signal for the modes: where the latest beat sits in a bar of four, 1, 2, 3 or 4, with 1 the first beat of the
bar. It counts the analyzer's own beats in fours and finds beat 1 from the snare (on beats 2 and 4) and the change of
chord (on beat 1). Today the slot is empty. `beats_per_bar` stays empty: every test song is in 4/4, so it cannot be
measured.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `bar_position` | - (empty) | 49.8 | 65.9 |

Score = share of the beats where the number is right; a random choice gets 25. Gate: no other signal moved, on the
open tracks and on the check tracks.

## What this result does not tell you
- It is near 100 on steady songs (Pumped Up Kicks 98, Palladium 97, Nightcall 96, Another One Bites The Dust 99) and
  near chance where the analyzer's beats run at double speed (Hotel California 20, Sucker for Pain 25).
- It assumes four beats to the bar.
- Nobody has seen it drive a light; no mode reads it.
- Cost on the Raspberry Pi not measured. Per tick: three small sums, a logarithm of 22 values; per beat (about two a
  second): the features of about ten beats.
