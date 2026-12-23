# Findings of run `2026-12-23_vocal_present_fine_notes`

**Result.** Fewer false voices, about as much singing missed. On the ten check songs, in real time, the detector reports a voice 4.7% of the time when nobody sings (6.6% in production) and misses 32.8% of the singing (33.1% in production).
The bar of 30% for missed singing is still not met. The two others are: false voice under 10% on average, under 25% on every song (the worst is Stayin' Alive, 15%).
Balanced score 83.7 open, 80.6 check (78.9 in production). Gate passed.

![Song by song](SONGS_vocal_present.png)

## What was done
A second network reads 120 finer bands and looks for the same small patterns at every pitch; its score is averaged with the one of the network in production (formulas in `PLAN.md`, code in `candidate_as_graded.py`). Learned from the same 150 songs.
The live code gives the scores of the trained network to 3e-6 (`replay.txt`).

## What was compared (`compare.txt`): each song graded by a network that never heard it, in real time

| Network | missed / false voice, 49 folder songs | 91 Jamendo songs | 10 open songs |
|---|---|---|---|
| 32 bands, small network | 25 / 9.7 | 24 / 8.3 | 16 / 6.8 |
| finer notes, same small network | 26 / 12.8 | 24 / 9.4 | 18 / 8.9 |
| finer notes, shared filters | 17 / 9.8 | 19 / 6.8 | 15 / 5.6 |
| **average of the first and the third (kept)** | 19 / 7.5 | 20 / 5.6 | 14 / 5.5 |

The threshold was chosen on the folder and Jamendo songs, so their figures are slightly flattering.

## Patterns
- Finer notes alone do not help. They help once the network treats a pattern the same way at every pitch.
- The gain expected on missed singing (5 points) did not show on the check songs. Six points or more better: Hotel California 29 to 19, Where Is My Mind 72 to 64, Sugar 14 to 5. Worse: Stayin' Alive 37 to 52, Nobody Rules the Streets 32 to 48. With eight songs that have singing, the average can hide a gain or a loss of a few points.
- The gain on false voices is where they were worst: Stayin' Alive 22 to 15, Nightcall 15 to 9, Bohemian Rhapsody 14 to 11.
- It still switches more often than the voice: 128 times against 98 in Hotel California (156 in production).
- The balance between the two mistakes is a choice. On songs never heard, a threshold of 0.5 instead of 1.5 misses 13% instead of 20%, with a false voice 10% of the time instead of 6%. It was not tried on the check songs.

## Cost
Spectrum and `vocal_present` together, on the PC: 0.24 ms a tick on average against 0.09 ms, out of 16.7 ms. Part of it is a spectrum computed twice, which a promotion would remove.

## Not tested
Microphone, Raspberry Pi, and how it looks on lights. Only the moments where two separation tools agree count, and nobody has listened to them. The check songs were read a third time for this signal.
