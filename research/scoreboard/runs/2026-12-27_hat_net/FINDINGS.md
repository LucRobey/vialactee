# Findings of run `2026-12-27_hat_net`: `hat` (2026-12-27)

## What I found
1. **The network installed for the snare already hears the hi-hat.** It learned five drums at once and only its snare answer was used. Reading its hi-hat answer gives 86.8 on the nine open songs and 86.1 on the nine check songs where two drum tools agree: it finds 89% of the hi-hats of the check songs, and 85% of what it reports is one. No second network, no new learning, 49 numbers more.
2. **The official score is 78.7 on both sets.** It counts one more song in each, Come Together (11 hi-hats, score 6) and Bohemian Rhapsody (39, score 12), where the two tools agree on less than half and only ADTOF is left. Both songs have almost no hi-hat.
3. **The hi-hat now has a second opinion.** DrumSep hears metal within 50 ms of 81% of the hi-hats ADTOF gives (14% if the same hits are moved by 0.11 s, so this is not chance). It does not say which metal: that it is a hi-hat and not a ride or a crash still rests on ADTOF.
4. **It rarely answers on rides and crashes, except on one song.** On the open songs with more than 20 of them it answers on 0 to 14%, but on 38% in Sweet Child O' Mine, where the strict score (rides and crashes count as mistakes) falls from 82 to 54.
5. **A simple rule is not far behind.** The sudden rise of everything over 9 kHz gives 77 on the same nine songs at its best threshold; the network adds 10 points.
6. **Without the look-ahead it is known 83 ms late**, like the snare, and the score stays (85.6 and 85.0, tolerance 100 ms).

## The mathematics
`music/SnareSignal.py` keeps 48 memory cells h, renewed 60 times a second from the 32 bands (formulas in the findings of `2026-12-25_snare_net`). Two answers are read from the same h:

```
s_snare = c1 . h + d1         already in use
s_hat   = c2 . h + d2         this run: c2 is 48 numbers, d2 one; probability = 1 / (1 + e^(-s_hat))
```

A hi-hat is declared when s_hat was over ln(0.70 / 0.30) = 0.847 (probability 0.70), has stopped rising, and the last one is more than 0.07 s old (sixteenths up to about 210 BPM). The network was taught to answer 4 ticks after the hit and the fall takes one more, so the hit was 5 ticks (83 ms) ago. With the look-ahead the slot is written at the right instant.

```
strength = level of the bands from 8 to 16 kHz at the hit / the loudest such level lately (forgotten over 8 s)
```

Half of the hits are under 0.72 to 0.78, a quarter under 0.52: it says more than the strength of the snare does.

Truth: a hi-hat grades when ADTOF has it in the mix and in the drum stem, and DrumSep's metal part jumps within 50 ms of it: 9 dB over the lowest level of the 50 ms before, up to 20 dB under the loud hits of the song. What only one tool gives, and ADTOF's rides and crashes, are neither right nor wrong. A hit counts when it falls within 50 ms.

## One moment, worked through
Another One Bites The Dust, hi-hat of the truth at 100.11 s. Scores from 100.10 s on, one per tick: -6.6, -6.2, -5.6, -3.7, -0.5, +2.5, +1.1. At +2.5 it is over 0.847; at +1.1 it has stopped rising. The hit is placed 5 ticks before that tick, at 100.117 s: 7 ms from the truth.

## What was tried
Replay on the nine open songs, best threshold of each (`judge.py`, output in `judge.txt`). All these networks were trained for the snare run; none was trained again.

| Variant | Kept or not |
|---|---|
| rise of the bands over 5, 6.5 and 9 kHz | no, 10 points or more under the network |
| **the installed network (`band4`)** | **kept: costs nothing** |
| the networks answering after 2, 3 and 6 ticks | no: 3 ticks is 1 point better, within the luck of one training, and would be a second network to run |
| trained again, 80 cells, changes of tone, fine bands | no, not better |
| mean of `band4` and `band3` | no: 89.5, 2.5 points for twice the cost |
| shortest gap 0.05 to 0.12 s | flat: 86.6 to 87.1 |

The threshold is flat from 0.56 to 0.71 (86 to 87) and falls after 0.77. Grade in the real analyser: 86.8, as in the replay.

Facts of the graded candidate (`facts.py`; its first lines say what each column is), open songs then check songs:

```
song   F1 found right | strict | cym | nodrum | live late | s25 s50 s75 | hits
01  81.9  92.5  73.5  54.5  38.3   2.3  80.2  86.7  45.6  70.9  98.2 602
03   nan   nan   nan   nan   6.7   0.0   nan   nan 100.0 100.0 100.0 23
05  98.4  98.9  97.9  95.0  13.5   0.0  97.7  83.3  42.5  69.8  93.2 1010
07  92.1  88.6  95.9  89.7   1.4   0.0  87.6  83.3  57.6  71.8 100.0 101
09  96.0  98.1  94.0  91.1   nan   2.8  94.8  86.7  27.3  42.2  68.2 971
11  74.8  74.1  75.5  73.6   nan   0.6  75.6  86.7  60.4  93.7 100.0 225
13  92.1  99.0  86.0  91.2   nan  13.6  90.3  83.3  39.7  69.5  94.6 741
15  70.2  59.8  85.0  69.8   0.0  10.7  70.2  76.7  72.4  85.6 100.0 145
17  82.6  79.8  85.6  73.4   0.0   0.9  82.3  80.0  57.6  80.4 100.0 185
19  93.1  97.1  89.5  92.5   nan   0.8  92.0  83.3  14.8  36.7 100.0 1384
mean  86.8  87.5  87.0  81.2  10.0   3.2  85.6  83.3  51.8  72.1  95.4

song   F1 found right | strict | cym | nodrum | live late | s25 s50 s75 | hits
02  93.6  98.6  89.1  92.4   nan   6.1  91.8  83.3  29.5  48.5  76.1 1216
04  79.1  99.2  65.7  73.5   nan   9.2  76.8  83.3  27.2  41.5  59.3 698
06   nan   nan   nan   nan   0.0   0.0   nan   nan 100.0 100.0 100.0 13
08  91.3  92.4  90.2  88.3   nan 119.4  85.6  86.7  57.5  84.8 100.0 761
10  76.8  65.1  93.7  76.2   nan   5.8  76.3  80.0  46.1  90.8 100.0 308
12  93.9  99.0  89.2  89.5   nan  25.9  93.6  80.0  25.0  72.3  91.5 1550
14  80.3  75.6  85.6  77.3   nan   0.0  80.3  83.3  59.1 100.0 100.0 222
16  84.1  96.7  74.4  70.8   nan   1.1  83.1  80.0  60.8  79.5  99.2 727
18  97.5  99.9  95.2  97.5   nan  16.3  97.3  83.3  69.8  91.9 100.0 1538
20  78.3  72.6  85.0  77.4   nan   9.2  79.9  80.0  39.9  74.9 100.0 756
mean  86.1  88.8  85.4  82.5   0.0  19.3  85.0  82.2  51.5  78.4  92.6
```

The high "nodrum" of Pumped Up Kicks is a stretch without a kick, which the truth calls "no drums"; hi-hats may well play there. Not listened to.

## What is still open
- Where Is My Mind: a third of what it reports is not confirmed, all along the song. Sucker for Pain from 140 to 200 s and Roadgame from 20 to 40 s too.
- Roadgame, Sugar, Nobody Rules the Streets: it misses 27% to 40% of the hi-hats.
- ADTOF taught the network and is one of the two judges: a mistake both share is not seen.
- The plan named Where Is My Mind as the second song without two tools; it is Bohemian Rhapsody.
- The same memory also holds a tom and a cymbal answer. Not graded here.
- Next for the lights: Stalagmites sparkles its canopy on a guess of the hi-hat; compare it with this signal, blind.
