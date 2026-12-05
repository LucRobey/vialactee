# Proposal to the owner: `bar_position` (run `2026-12-04_bar_on_planned_beats`, 2026-12-04)

## What is proposed
On slow songs whose beats the lights receive at double speed, the bar counter counts eight of those beats per bar,
two per position, instead of four. It switches by itself when the tempo judge says the song is half as fast as the
beats played. On every other song nothing changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `bar_position` | 62.0 | 65.3 (production 57.7) | 71.5 |

Gate: passed on both track sets; every other signal identical. Biggest gains: Sucker for Pain 26 -> 87, Where Is My
Mind 24 -> 73, Hotel California 23 -> 56, Bohemian Rhapsody 31 -> 44, Come Together 39 -> 49.

## What this result does not tell you
- Message In A Bottle loses 6 points (48 -> 42): the tempo judge halves this fast song part of the time.
- Nobody Rules the Streets stays at 47 (85 before the beat promotion): not this problem, not explained.
- Even on perfect beats the evidence of where the bar starts gets about 70: the next gains need better downbeat cues.
- Cost not measured on the Raspberry Pi (a few vector operations per beat). Nobody has watched it on the lights.
