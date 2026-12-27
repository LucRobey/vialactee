# Findings of run `2026-12-27_bass_present_level`: `bass_present` (2026-12-27)

**Dropped.** A small network plus a simple rule was asked to beat the simple rule alone on the ten check songs. It did not: 86.2 against 86.5. The simple rule is taken up in run `2026-12-27_bass_present_simple`.

## What I found
| Missed / wrongly on, % (balanced score) | Network + rule | Simple rule alone |
|---|---|---|
| 49 folder songs, networks that never heard them | 8 / 24 (86.2) | 14 / 27 (about 80) |
| ten open songs, the same way | 19 / 26 (77.5) | 9 / 33 (79.0) |
| **ten check songs, in the real analyser** | **6.8 / 20.9 (86.2)** | **7.0 / 20.1 (86.5)** |

1. **The network helps on the 49 folder songs (+6) and not on the 20 songs of the truth.** I do not know why. The folder songs are three extracts of 32 s each, the others are whole; it may also be chance over ten songs.
2. **It fails outright on a high bass line.** In Sweet Child O' Mine it misses half the bass, in Palladium half too (the rule: 4% and 2%).
3. **What fools both is another instrument playing low.** Where the rule says bass and both tools say none, the bass is 26 to 51 dB under the mix, and guitars or keyboards are 3 to 6 dB under it in five open songs of ten (`why.py`).
4. **Two thresholds instead of one cost nothing** and bring the switches down to the truth's rate (`steady.py`). Kept for the next run.
5. Three networks averaged, more dropout, other inputs and answering later change little (`mix.txt`).

## The mathematics
At the head of `candidate_as_graded.py`. Score of a song = mean of (yes while the bass plays) and (no while it does not), over the moments where Demucs and Open-Unmix agree.

## Reliability
- The 85.6 on the open songs in `OPEN.md` is flattering: the final network learned from them too.
- The network was compared with the rule on 10 check songs: a difference of 0.3 means "no difference", not "worse".
- Several check songs hold little "no bass" (12 to 36 s in six of them), so one passage moves their score a lot.
