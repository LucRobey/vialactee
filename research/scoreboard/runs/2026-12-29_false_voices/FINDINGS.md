# Findings of run `2026-12-29_false_voices`

**Result: archived, nothing changes in the main analyser.** False voices do fall, but `vocal_level` follows the singing 1.7 points less well on the check songs. The limit written before the check was 1 point.

![False voices, song by song](FALSE_VOICES.png)

| Ten check songs | Now | This run | Limit written before |
|---|---|---|---|
| `vocal_level` over 0.3 with nobody singing | 5.5% | 3.3% | at most 4.5%: met |
| `vocal_level`, official score | 75.9 | 74.2 | at least 74.9: **missed** |
| `vocal_present`, official score | 80.4 | 79.8 | at least 79.4: met |
| `vocal_present` yes with nobody singing (with live sound) | 1.9% (4.7%) | 1.3% (3.5%) | |
| `vocal_present` no during singing (with live sound) | 29.1% (32.7%) | 31.3% (34.4%) | |

## What was tried
No new network. The two networks of `vocal_present` and the one of `music/FamilyEar.py` check each other (formulas in `candidate_as_graded.py`). `gate.py` and `vote.py` compare the settings on 49 folder songs, each heard by networks that never learned from it.

## Patterns
- The loss is small and everywhere: all eight graded check songs lose 0.6 to 2.6 points. It is the price of the method, not one bad song.
- The two networks of `vocal_present` miss quiet and held singing. When they are asked for their opinion, the level inherits those misses: the songs losing most (Nobody Rules the Streets, Where Is My Mind) are among those they miss most.
- Sugar stays the worst song (25 to 15%): there all three networks hear a voice where the separation tools hear none. Nobody has listened to those moments.
- The folder songs promised no loss (89.1 to 89.0). They are easier than the check songs, so they are too kind a judge of what is lost.
- `vocal_present` with three votes trades 0.6 points fewer false voices for 2.2 points more missed singing. Nightcall loses 6 points.

## What it suggests next
Mixing answers after the fact only moves the balance. A real gain needs an ear that learns the difference: train again with a heavier price on a voice heard where there is none, and with more songs without singing. The 93 Jamendo songs have singing marked by hand, which can replace the separation tools as the judge there.

## Not tested
How it looks on lights. The check songs were read once for this run. A setting graded on the open songs was changed before the check, as told in `PLAN.md`.
