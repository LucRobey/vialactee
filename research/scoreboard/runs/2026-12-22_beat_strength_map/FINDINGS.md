# Findings of run `2026-12-22_beat_strength_map`: `beat_strength` (2026-12-22)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found

1. **Reading 0 at 12 dB under the loud hits instead of 20 dB makes the signal follow the truth better, on both sets.**
   77.0 -> 78.5 on the open songs (grade), 78.5 -> 80.7 on the check songs (check). Over the 20 songs, 16 are better,
   2 equal, 2 lower: Pumped Up Kicks (-3.0) and Sucker for Pain (-0.9). Every other signal is exactly equal.
2. **Soft beats now look soft.** On the nine open songs that have beats the truth calls soft (under 0.5), those beats
   averaged 0.45 to 0.62 and now average 0.11 to 0.43. Beats the truth puts at the top stay at 0.96 to 1.00
   (`moment.txt`, live recordings).
3. **The best setting of the sweep was a trap.** 0 at -11 dB and 1 at -5 dB replays at 79.9, but most of that comes
   from Another One Bites The Dust (44 -> 65). Its truth is at the top on 99% of the beats, so its score rests on
   almost nothing. Without that song the order turns: production 80.7, the -11/-5 setting 81.6, the kept one 82.3.
4. **The top of the scale should stay where it is.** Moving it from -3 to -5 dB raises the share of beats stuck at 1
   from 64% to 78% (mean of the open songs), which hides accents. The kept change leaves that share alone.
5. **It gains more than the earlier proposal** (`2026-12-08_beat_strength_decay`, still waiting): 80.7 against 79.2 on
   the check songs, with one changed constant instead of a new measurement. Offline on the open songs the two together
   give nothing more (78.4 against 78.5, `fair_map.txt` of that run).

## The mathematics

Steps 1 to 3 are production's (`music/BeatStrengthSignal.py`), unchanged. Only step 4 changes.

**Step 1, the low onset of tick k (60 ticks a second), in dB.** How much the low end rises at this instant:

```
x(k) = 10 * log10( dE_0(k) + dE_1(k) + dE_2(k) + dE_3(k) + 1e-6 )
```

`dE_b(k)` is the rise of band b since the previous tick, 0 when it falls. Bands 0 to 3 sit near 100, 180, 280, 380 Hz.

**Step 2, the reference.** How strong this song's loud hits are:

```
h(k) = max of x over the last 0.5 s
ref  = level under which 95% of the h heard so far lie (old ones fade with a time constant of 60 s)
```

**Step 3, the hit near the instant e that the speakers play.** The largest rise within 4 ticks (67 ms) either side:

```
m(e) = max{ x(j) : e - 4 <= j <= e + 4 }
```

**Step 4, the scale.** `u` is how far that hit is under the loud hits, in dB (0 = as loud, -10 = a tenth of the rise):

```
u = m(e) - ref
before:  value = clip( (u + 20) / 17, 0, 1 )        0 at -20 dB, 1 at -3 dB, slope 1/17 per dB
now:     value = clip( (u + 12) /  9, 0, 1 )        0 at -12 dB, 1 at -3 dB, slope 1/9 per dB
```

`clip` holds the result between 0 and 1. The new value follows from the old one, `now = max(0, (17 * before - 8) / 9)`,
which is how the candidate computes it.

**The truth.** The level of the drums alone, separated by one model (Demucs): its largest value within 60 ms of the
beat, 0 at 28 dB and 1 at 6 dB under the song's loud level. It hears drums only and measures their level; the
candidate hears the whole mix and measures the rise of its low end.

**The grade.** The correlation (Pearson) between the two, beat by beat, per song, then averaged. A plain change of
slope would not move a correlation: the gain comes from where the scale stops. Beats between -20 and -12 dB used to be
spread from 0 to 0.47 and now all read 0, as in the truth. That reading is my explanation, not a separate test.

## One moment, worked through

Genesis, live recordings (`moment.txt`):

| Beat | Truth | u, under the loud hits | Before | Now |
|---|---|---|---|---|
| 70.44 s | 0 | -9.9 dB | (-9.9 + 20) / 17 = 0.60 | (-9.9 + 12) / 9 = 0.24 |
| 107.26 s | 0 | -3.8 dB | 0.95 | 0.91 |
| 42.75 s | 1 | -4.9 dB | 0.89 | 0.79 |
| 38.63 s | 1 | -3.0 dB or louder | 1.00 | 1.00 |

The second line is what the scale cannot repair: the low end rises almost like a loud hit while the drums are silent.

## What was tried

Mean score of the 10 open songs, offline replay (`sweep_map.py`, `sweep_map.txt`) unless marked.

| Family | What changes | Score | Kept? |
|---|---|---|---|
| Production | 0 at -20, 1 at -3 dB | 77.1 | |
| Zero only | 0 at -15 / -13 / **-12** / -11 / -10 / -8 dB, 1 at -3 | 78.0 / 78.4 / **78.5** / 78.2 / 77.7 / 74.9 | **-12 kept** |
| Top only | 1 at -6 / -4 / -2 / 0 dB, 0 at -20 | 74.7 / 77.4 / 76.0 / 73.8 | dropped: +0.3 at best |
| Both | best is 0 at -11, 1 at -5 | 79.9 | dropped: finding 3 and 4 |
| Wider window | 100 ms either side, 0 at -12, 1 at -3 | 78.7 | dropped: +0.2 for a second change |
| **Grade 1** | kept setting, live | **78.5**, production 77.0, gate passed | |
| **Check** | same | **80.7**, production 78.5, gate passed | |

One constant was fitted. The score is flat around it: within 0.3 point from -13 to -11 dB. 146 settings were swept.
Choosing the top setting on nine songs and scoring the tenth gives 77.1 to 77.6 against 77.1, so taking the top of the
table blindly would have gained almost nothing. The kept setting was judged by the check instead.

## What is still open

- **Pumped Up Kicks (-3.0, check) and Sucker for Pain (-0.9)** get worse. Not looked into.
- **Low notes that rise like a drum hit** (Genesis 107.26 s).
- **The truth is one model's opinion**, accepted by the owner on 2026-12-04, and at its top on most beats.
- **Not measured on the Raspberry Pi.** Promoted, it is one constant (`FLOOR_DB`), so no added work is expected. The
  +29% in `OPEN.md` compares runs made under different load on this PC and says nothing about the candidate.
