# Findings of run `2026-12-23_vocal_present_more_songs`

**Result.** A small gain. On the ten check songs, in real time, the detector misses 33.1% of the singing (37.2% before) and reports a voice 6.6% of the time when nobody sings (6.0% before).
The bar for missed singing was 30%: it is not met. The two others are (false voice under 10% on average, under 25% on every song; the worst is Stayin' Alive, 22%). It turns on in 0.55 s instead of 1.1 s, off in 0.35 s.
Balanced score 83.8 open, 78.9 check (77.3 before). Gate passed.

![Song by song](SONGS_vocal_present.png)

## What was done
The same network (formulas in `VocalPresentAudioAnalyzer.py`), learned from 150 songs instead of 59. The 91 new ones are the Jamendo corpus for singing voice detection, where people marked the voice.
Two of its 93 songs were left out: their marks do not fit the recording. `research/analyzer_trials/jamendo_songs.py` prepares them; nothing of the corpus is committed.

## What was compared (`compare.txt`): each song graded by a network that never heard it, in real time

| Network | missed / false voice, 49 folder songs | 91 Jamendo songs | 10 open songs |
|---|---|---|---|
| 48 values, 1000 steps | 23 / 9.6 | 23 / 8.8 | 16 / 6.9 |
| **48 values, 2500 steps (kept)** | 25 / 8.2 | 25 / 7.5 | 17 / 7.0 |
| 96 values | 22 / 10.6 | 22 / 8.9 | 16 / 8.3 |
| 96 values, more dropout | 28 / 8.8 | 26 / 7.9 | 18 / 6.9 |
| 64 values, answers 0.5 s late | 25 / 12.5 | 26 / 9.6 | 17 / 9.5 |

The threshold was chosen on the folder and Jamendo songs, so their figures are slightly flattering.

## Patterns
- On the Jamendo songs, judged by people's marks, the errors are the same size as on the folder songs, judged by the separation tools: the two ways of knowing agree on how good the detector is.
- Size, length of learning and averages of several networks all end near the same place: about a quarter missed for 8 to 9% false. The limit is probably what the network is given (32 bands), not the network. Not proven.
- Where Is My Mind stays bad (72% missed). Its singing is not understood by this detector, and nobody has checked the tools' answer there by ear.
- Stayin' Alive moved from 51% missed and 4% false to 37% and 22%.
- With one threshold it switches more often than the voice does: 156 times against 98 in Hotel California. A mode that reads it should not flash on each change.

## What next
Give the network finer notes than 32 bands, or listen to Where Is My Mind to check the truth. More songs of the same kind would probably add little.

## Not tested
Microphone, Raspberry Pi, and how it looks on lights. The check songs were read a second time for this signal, so a difference of a few points between the two runs is not certain.
