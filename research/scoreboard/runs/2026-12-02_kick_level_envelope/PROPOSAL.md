# Proposal to the owner: `kick_level` (run `2026-12-02_kick_level_envelope`, 2026-12-02)

## What is proposed
A new signal for the modes: how loud the kick drum is, from 0 to 1, at every moment. It jumps when a kick hits,
louder kicks higher, and falls back within a fraction of a second, so a light can breathe with the kick drum. It is
built from the lowest bands of the sound, and a held bass note under the kicks reads low because only what sticks out
of the bass counts. Today the slot is empty; the closest thing a mode could read (the lowest band) follows the kick
less well and lets the bass in.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `kick_level` | - (empty) | 67.9 | 68.1 |
| best stand-in, "lowest band" | 63.4 | 59.7 | 63.4 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

Score = how closely the signal follows the kick level of the truth (correlation, 100 = exactly), on the moments where
two drum separations agree; 18 of the 20 songs.

## What I ask you
Under your rule of 2026-12-01 ("if the results are better, use the better one"), this goes into the main analyzer
as a new signal, with the modes left as they are (none reads `kick_level` today). Say no if you want to see it first.

## What this result does not tell you
- 68 is a fair follow, not a close one. It is weakest on Piece of My Heart (54: a live recording where the kick finder
  misses half the kicks), Come Together and Genesis (56 and 54).
- The truth comes from two separation models that agree on 20% to 75% of the time, depending on the song; Sugar and
  Sucker for Pain are not graded at all.
- Nobody has seen it drive a light.
- One tick of delay matters for this signal: written 17 ms late, it scored 3.2 points lower. It is written on time.
- Cost on the Raspberry Pi not measured: about 30 comparisons and a logarithm per tick.
