# Findings of run `2026-12-25_snare_net`: `snare` (2026-12-25)

## What I found
1. **A small network hears the snare well.** 86.3 on the open songs, 85.0 on the check songs. On the nine check songs whose truth two tools share: 89.6, it finds 92% of the snares and 88% of what it reports is one. The drum label of each beat gives 38.9 (open) and 24.3 (those nine).
2. **The snare now has a truth worth using.** DrumSep, built by other people on another principle, confirms 91% of ADTOF's snares on average, 95% or more on 14 songs of 20. They disagree on Palladium (18), which is not on checked truth.
3. **A simpler rule is not enough.** The rise of the 1.8 to 5 kHz range, close to what Stalagmites watches, gives 40.0 at its best threshold: voices and hi-hats rise there too.
4. **It needs four ticks.** Answering 33 ms after the hit gives 81.3 and 67 ms gives 85.9, but two trainings of the same network differ by up to 4 points, so the gain is likely, not certain.
5. **Its worst passage:** Plastic People, 280 to 300 s: 61 hits that neither tool hears.

## The mathematics
60 times a second, from the 32 bands b of the front end (ln is the natural logarithm):

```
L    = mean level of the last 3 s: L <- q L + (1 - q) ln(1 + mean b),   q = e^(-1/180)
x    = ln(1 + b) - L                 loudness of each band against the song's recent level
r    = x(now) - x(3 ticks ago)       what has just risen
v    = tanh(A (x, r) + a)            48 mixtures of the bands; (x, r) first put on a common scale
h    = GRU(v, h)                     48 memory cells: each keeps, or replaces, what it held
s    = c . h + d                     the score; probability = 1 / (1 + e^(-s))
```

A hit is declared when s was over 1.153 (probability 0.76), has stopped rising, and the last hit is more than 0.1 s old. The network was taught to answer 4 ticks after the hit and the fall takes one more, so the instant of the hit is 5 ticks (83 ms) ago. With the look-ahead the slot is written at the right instant.

Strength = level of the bands from 1.8 to 5 kHz at the hit / the loudest such level lately (forgotten over 8 s). It is 0.87 or more for three hits in four, so it tells little.

Learning: 142 songs outside the 20 (49 of the folder, 93 of Jamendo), ADTOF on the mix as teacher; uncertain hits (0.1 to 0.3) ignored; the tone of each extract changed at random so that the mix does not matter; 4000 steps of 24 extracts of 4 s. The network also learned kick, tom, hi-hat and cymbal; only the snare is used.

Truth: a snare grades when ADTOF has it in the mix and in the drum stem, and DrumSep's snare part jumps by 9 dB within 50 ms of it. A hit that only one tool gives is neither a snare nor a mistake. A hit counts when it falls within 50 ms.

## One moment, worked through
Sweet Child O' Mine, snare of the truth at 60.49 s. Scores from 60.48 s on, one per tick: -7.8, -7.2, -6.0, -2.4, +1.0, +1.9, -0.6. At +1.9 it is over 1.153; at -0.6 it has stopped rising. That tick is 60.583 s, so the hit is placed 5 ticks before, at 60.500 s: 10 ms from the truth.

## What was tried
Replay on the open songs, best threshold of each (`judge.py`, `ens.py`):

| Variant | Score | Found / right | |
|---|---|---|---|
| 32 bands, answer after 2 ticks | 81.3 | 86 / 79 | |
| after 3 ticks | 81.6 | 81 / 85 | |
| **after 4 ticks** | **85.9** | **93 / 82** | kept |
| the same, trained again | 82.3 | 89 / 80 | shows the luck of one training |
| after 6 ticks | 84.6 | 89 / 83 | later, not better |
| 80 cells | 85.2 | 92 / 82 | larger, not better |
| stronger changes of tone | 83.4 | 85 / 85 | |
| 32 bands and 120 fine bands | 78.2 | 84 / 76 | learns the learning songs by heart (a guess) |
| mean of four networks | 87.3 | 89 / 88 | 1 point for four times the cost |

The threshold is flat: 0.72 to 0.80 changes the score by less than a point and a half. The kept training is the best of its two, so the open score is a little flattering; the check score is not.

Facts of the graded candidate (`facts.py`), open songs then check songs. "Strict" also counts as a mistake a hit that only one tool hears.

```
song | F1 found right | strict F1 | false a minute without kick | real time F1 at 50 100 150 ms, median lateness
01  98.1  98.4  97.7  95.9   1.2   0.0  97.7  98.1  83.3
03  75.3  93.8  62.9  64.2   0.0   0.0  76.2  76.2  83.3
05  92.6  93.1  92.0  83.8  13.1   2.1  92.2  92.7  83.3
07  73.9  93.8  60.9  60.1   0.0   5.5  74.5  75.2  83.3
09  88.6  81.3  97.3  85.5   2.8   0.9  85.2  88.6  90.0
11  88.0  81.1  96.3  87.7   0.6   0.0  88.0  88.0  83.3
13  88.2  94.0  83.1  84.0   0.0   4.5  87.3  88.2  86.7
15  96.2  93.6  99.0  95.3   0.7   0.0  96.2  96.2  76.7
17  78.5  98.1  65.4  64.4   0.9   0.0  78.2  81.2  80.0
19  83.5  95.0  74.5  80.5  64.8   3.0  82.0  83.5  83.3
mean  86.3  92.2  82.9  80.1   8.4   1.6  85.8  86.8  83.3

song | F1 found right | strict F1 | false a minute without kick | real time F1 at 50 100 150 ms, median lateness
02  92.6  97.5  88.1  87.3   5.4   0.9  92.6  92.6  83.3
04  93.3  93.7  93.0  92.0   6.6   0.0  90.5  93.3  86.7
06  92.7  87.4  98.8  91.7   0.0   2.2  91.6  92.7  86.7
08  93.8  97.2  90.5  90.5  36.7   0.0  93.8  93.8  83.3
10  87.2  85.7  88.7  82.9   0.0   0.0  87.2  87.2  80.0
12  88.2  91.5  85.2  82.1   1.5   0.0  88.0  88.4  86.7
14  93.2  98.8  88.2  91.4  10.3   0.0  93.2  93.2  80.0
16  87.9  91.0  85.1  85.1   7.8   0.5  88.4  88.4  76.7
18   nan   nan   nan   nan   0.0   nan   nan   nan   nan
20  77.4  84.5  71.3  69.3   6.9   6.7  78.9  79.1  83.3
mean  89.6  91.9  87.7  85.8   7.5   1.1  89.4  89.9  83.0
```

## What is still open
- Without the look-ahead each snare comes 83 ms late (measured with look-ahead 0). The score stays: 85.8 and 89.4 with a tolerance of 100 ms. Whether 83 ms is visible has to be seen.
- ADTOF taught the network and is one of the two judges: a mistake both share is not seen.
- Come Together, Piece of My Heart, Genesis: a third to 40% of the hits it reports are not confirmed snares.
- The hi-hat could be made the same way: the network already learned it, but its truth has one tool only (DrumSep gives cymbals as one group).
