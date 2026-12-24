# Findings of run `2026-12-23_vocal_present_held_notes`: `vocal_present` (2026-12-23)

Dropped before the check. No candidate was written: the networks were compared offline, on songs they had never heard.

## What I found
1. **The extra examples teach a little, not enough.** At the same rate of false voices as today (3.3% on the 140 songs outside the truth), the best average of the two networks hears 15% of the singing after 160 s in Where Is My Mind, against 6% today. The plan asked for 30%.
2. **The finer-notes network does not need them.** Alone, as it is today, it already hears 39% of that ending at the same false voices. Learned with the held sounds it hears 16% to 36%.
3. **Using the finer notes alone costs too much elsewhere.** Missed singing goes from 11.1% to 15.1% on the open songs and from 16.1% to 18.7% on the others.
4. **More examples were not better.** Twice as many raised false voices at a fixed threshold (fine notes alone, over 1.5: 3.7% to 5.7% on the open songs).
5. Two versions with the finer notes alone pass the 30% at today's false voices (33% and 36%). They are dropped too: they miss 16.2% and 19.4% of the singing on the open songs, against 11.1%. The plan set no limit on this before the check; it should have.

## The mathematics
Sounds of 6 s, made by `held_sounds.py`: 400 sung vowels of the open songs held by repeating one spectrum with running phases and darkened by 6 to 24 dB an octave; 400 computed voices (harmonics k of f0 with weight k^-tilt, through the resonances of "u", "o", "m"); 800 held instruments (flute, organ, synth pad, square lead, pure tone, strings). They go through the real front end, which gives bands s.

Mixed into a learning song, whose input is x = ln B minus its 3 s level (powers add):

```
g  = 10^(d/20) * mean(e^x)          d drawn from -10 to +4 dB
x' = ln( e^(2x) + (g s)^2 ) / 2     then minus the 3 s average of the change of level
r  = g * mean(s) / mean(e^x)        loudness of the added sound against the song
```

Held voice: the answer becomes "voice" where r > 0.25, and is not graded for 0.08 < r < 0.25. Held instrument: the answer does not change. 15% of the learning pieces get a voice and 15% an instrument (30% and 30%, or 30% and 10%, in the other versions).

Score = mean of the two networks (32 bands, 120 fine bands); `vocal_present` = score > threshold. Truth: the two separation tools where they agree, hand marks for the 91 Jamendo songs, the owner's ear for 04.

## One moment, worked through
Where Is My Mind, 207 to 209 s, someone sings. Today: 32 bands -4.5, fine notes +1.3, mean -1.6, under 1.5: no voice. With the held sounds: -2.3 and +0.1, mean -1.1: still no voice. The 32 bands say no less strongly, and the fine notes are less sure.

## What was tried
Offline, 5 folds over 150 songs, each graded by a network that never heard it. Thresholds set so that all have today's false voices outside the truth (`same_false.py`). "Same, trained again" shows how much one training differs from another. All numbers in %.

| version | threshold | open false/missed | outside missed | dark singing heard | 04 false/missed | 04 end heard |
|---|---|---|---|---|---|---|
| today: 32 bands + fine notes | 1.50 | 3.5/11.1 | 16.1 | 53% | 1.5/62.5 | 6% |
| same, 32 bands trained again | 1.55 | 3.4/10.4 | 16.7 | 54% | 1.7/57.7 | 7% |
| fine notes of today alone | 2.16 | 2.4/15.1 | 18.7 | 57% | 2.6/48.9 | 39% |
| 32 bands with held sounds + fine of today | 1.60 | 3.2/12.1 | 16.3 | 51% | 1.7/55.6 | 14% |
| 32 bands with twice as many + fine of today | 1.67 | 2.8/12.9 | 16.2 | 58% | 1.7/56.7 | 15% |
| fine notes with held sounds alone | 2.11 | 2.7/16.2 | 19.5 | 60% | 1.4/55.4 | 33% |
| ... twice as many | 2.29 | 3.7/18.5 | 20.7 | 54% | 1.8/61.2 | 16% |
| ... twice as many voices, fewer instruments | 2.39 | 3.3/19.4 | 20.5 | 52% | 1.5/55.1 | 36% |
| both with held sounds | 1.56 | 3.9/12.2 | 16.4 | 55% | 1.8/59.8 | 12% |
| both, twice as many | 1.75 | 3.3/14.5 | 17.1 | 55% | 1.5/63.7 | 8% |
| both, 32 bands normal, fine more voices | 1.74 | 3.3/13.6 | 17.2 | 51% | 1.6/59.4 | 15% |

All thresholds: `judge6.txt`, `judge6b.txt`. Training: `learn6.py`. The scripts read and write the uncommitted folder `research/scoreboard/output/voice/`.

## What is still open
- Whether the made-up sounds are too far from a real held "ooh" was not tested; it is a guess. Real recordings of singers holding vowels would test it (a download).
- "Dark singing heard" rests on 9 to 36 s of music: a few points of difference mean nothing.
- One training per version. 04 steered this run and is no longer blind. The check songs were not used.
