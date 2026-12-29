# Findings of run `2026-12-29_strict_ear`

**Result.** On the ten check songs the level shows a voice 4.2% of the time when nobody sings, 5.5% today, and it follows the singing as well as today (76.6, 75.9 today). Both limits written before the check are met. The gain is smaller than expected (about 3%).

![False voices, song by song](FALSE_VOICES.png)

| Ten check songs | Now | This run | Limit written before |
|---|---|---|---|
| level over 0.3 with nobody singing | 5.5% | 4.2% | at most 4.5% |
| official score of `vocal_level` | 75.9 | 76.6 | at least 74.9 |
| level under 0.15 while someone sings | 4.8% | 3.9% | |

On the open songs, which both networks learned from: false voices 3.9 to 0.9%, score 86.7 to 85.0.

## What was done
A second network, same shape and same songs as `music/FamilyEar.py`, for which a level given where nobody sings cost 12 times more. The level is the mean of the two (formulas in `PLAN.md`, code in `candidate_as_graded.py`). The live code gives the levels of the trained network to 5e-4.

## Patterns
- Seven songs have fewer false voices or none at all. Best: Hotel California 8 to 3%, Stayin' Alive 5 to 1%, Sugar 25 to 18%.
- **Flashback gets worse, 6 to 12%.** It has no singing. Sugar stays the worst song.
- The official score moves by no more than 2 points on seven of the eight graded songs. The mean rises because of Where Is My Mind (66 to 72), so read it as "no loss", not as a gain.
- Songs no network had heard promised more (7.8 to about 4%, 49 folder songs). The check songs are harder.

## Cost
0.03 ms a tick on average on the PC, 0.4 ms at worst, out of 16.7 ms. Only `vocal_level` moves in the 20 songs.

## Not tested
How it looks on lights: none reads `vocal_level` yet. False voices are counted where two separation tools hear no voice; nobody has listened to those moments. The check songs were also read by the previous run of the same day; nothing here was chosen from them.
