# Proposal to the owner: `beat_strength` (run `2026-12-04_beat_strength`, 2026-12-04)

The run was first closed as archived, because its truth comes from one drum separation model. The owner then
answered the question of `research/OWNER_QUESTIONS.md` with "(b) Accept one model" (2026-12-04). The archive's
only reason is gone, so the run was turned into this proposal (by hand: `cycle close` does not reopen a closed run).
Nothing was graded again.

## What is proposed
A new signal for the modes: how hard the drums hit around now, from 0 to 1. At a beat, it says how strongly the
drums mark that beat. It is near 1 on a beat where the whole kit hits and low where the drums are quiet or absent.
It is built from the sudden rises of the lowest bands of the sound, placed under the level of the song's loud hits.
Today the slot is empty. The closest thing a mode could read, `loudness`, follows the truth less well.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `beat_strength` | - (empty) | 77.0 | 78.5 |
| `loudness` read at the beats (open tracks only) | - | 67.6 | not measured |

Gate: no other signal got worse, on the open tracks and on the check tracks.

Score = how closely the value at each beat follows the truth's strength of that beat (correlation, 100 = exactly).

## What I ask you
Under your rule of 2026-12-01 ("if the results are better, use the better one"), this goes into the main analyzer
as a new signal, with the modes left as they are (none reads `beat_strength` today).

## What this result does not tell you
- The truth is the drum track of one separation model (Demucs). You accepted that on 2026-12-04.
- The truth is at its top value on most beats (58% to 99% depending on the song), so the score mostly measures
  "drums or no drums" and not the accents of the drums. On Another One Bites The Dust the truth is constant, and the
  score there (44) is noise.
- Bass and guitar notes leak in. Sweet Child O' Mine's guitar intro, with no drums, reads 0.34 to 0.86.
- It is not held from beat to beat: it moves between beats too (median 0.73 over all moments).
- Nobody has seen it drive a light.
- Cost on the Raspberry Pi not measured. Per tick: a 200-bin running sum, about 40 comparisons and a logarithm.
