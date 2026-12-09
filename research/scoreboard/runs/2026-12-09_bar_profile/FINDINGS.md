# Findings of run `2026-12-09_bar_profile`: `bar_position` (2026-12-09)

Only numbers that were measured; an explanation that was not tested is marked as a guess.

## What I found

1. **A change of notes tells beat 1 from beat 3.** Added to production's bar counter as one more clue, it gives the
   right beat number on 71.1% of the beats of the open songs (67.6 before) and **81.7% of the check songs (72.4
   before)**. No other signal moved. 13 songs gain, 3 stay, 4 lose, 3.6 points at most.
2. **The gain sits on five songs:** Nobody Rules the Streets +45, Flashback +21, Message In A Bottle +18, You Know I'm
   No Good +17, Sugar +17. The middle song of the 20 gains about one point.
3. **The idea as written in the work list failed.** A measured bar profile of kick, snare and hats (16 points a beat)
   used instead of the hand-set rule replays at 53 to 56, against 69 for production (each song scored with weights
   learned on the nine others). The reason: at 1 and 3 the drums look almost the same (kick +0.88 and +0.70 spreads,
   snare +0.47 and +0.36, hats +0.67 and +0.75). Drums tell 1 and 3 from 2 and 4; they do not tell 1 from 3.
4. **Counting two beats off (1 taken for 3) was the largest error on the open songs**: 15.6% of the beats, against
   9.8% one late and 7.0% one early. The change of notes is stronger on 1 than on 3 on 7 of the 10 open songs, by 0.34
   spreads on average; the kick's level and the loudness of the bands are no guide (5 or 6 songs of 10).
5. **A profile each song teaches live adds at most a point and is risky.** It agrees with the count it is learned from,
   so it can lock on a wrong one: You Know I'm No Good and Plastic People fell to 0-3.

Surprise: the check songs gained more (+9.3) than the songs it was tuned on (+3.5). I expected about +1 there (a guess
from a test where the best of 144 settings on nine songs, tried on the tenth, scored 66, under production).
Nearly half of it is one song, Nobody Rules the Streets (+45): without that song the check songs gain +5.3.

## The mathematics

Production's counter is unchanged but for one term. At each planned beat, at tick a (60 ticks a second), h is the usual
beat interval in ticks.

**1. The notes of each tick**, made independent of loudness. c(k) is the front end's chroma: 12 numbers, how strong each
of the 12 notes (do, do sharp, ... si) is at tick k.

```
n(k) = c(k) / |c(k)|             |c| = square root of the sum of the 12 squares
```

**2. How much the notes change across the beat.** The mean notes of the two beats after, minus those of the two before:

```
NOTES = | mean of n over [a, a + 2h)  -  mean of n over [a - 2h, a) |
```

0: the same chord goes on. Two beats (about a second) because that is half a bar: a chord that changes on the 1 fills
the two beats after it.

**3. Unusual or not**, for this song: m and s are the running mean and spread of NOTES over about the last 64 beats.

```
z(NOTES) = (NOTES - m) / s
```

**4. The evidence for positions 1 to 4.** Production's terms: B the snare, L the kick, CHG the change of the spectrum's
shape over one beat. The new term is the last of C:

```
B = z(MID) + 0.5 z(HIGH)                       snare: 2 and 4
C = 0.4 z(CHG)  +  0.2 z(NOTES)                something new starts: 1 rather than 3
L = 0.3 z(LOW)                                 kick: a little more on 1
e = ( -B + C + L,  B,  -B - C,  B )            for positions 1, 2, 3, 4, each kept between -3 and +3
```

**5. The count** (production's): the score S(p) of each position moves on by one at each beat, adds e(p), and adds half
the evidence of the beats of the 5 s already heard. The position shown is the best. For the last beats ahead, whose two
beats after are not heard yet, the term is left out.

**The truth it is compared with:** the beat numbers on which two downbeat trackers agree, at each beat.

## One moment, worked through

You Know I'm No Good (open song), beat at 25.68 s. The truth says 1; production said 3 (`moment.py 09 25.5 1`).

| Quantity | Value |
|---|---|
| NOTES | 0.311; this song's usual m = 0.193, spread s = 0.060, so z(NOTES) = +1.98: a clear change of chord |
| z(MID), z(HIGH) | -1.14, -1.51: no snare, so B = -1.14 + 0.5 x -1.51 = -1.89 |
| z(CHG), z(LOW) | +0.18, -0.08 |
| C | 0.4 x 0.18 + 0.2 x 1.98 = 0.07 + 0.40 = 0.47 |
| e(1) | 1.89 + 0.47 - 0.02 = **2.34** |
| e(3) | 1.89 - 0.47 = **1.42** |
| S + beats ahead, for 1 / 2 / 3 / 4 | **6.0** / -10.9 / 4.3 / -11.5: position 1 |

Without the notes, e(1) = 1.94 and e(3) = 1.82: the beat would say almost nothing.

## What was tried

Open songs. "Fast" = `fast.py`, a quick replay (production reads 69.1 there); "exact" = the candidate's code on the
recordings (`exact.py`; production 67.6, as graded).

| Variant | Score | Source | Kept? |
|---|---|---|---|
| production | 69.1 / 67.6 | fast / exact | baseline |
| measured profiles of kick, snare, hats, learned on nine songs (48 values a beat) | 53 to 56 | fast, `fit.py` | no |
| ... plus the two changes (spectrum, notes) | 55 to 62 | fast, `fit.py` | no |
| production's four clues, weights learned | 59 to 69 | fast, `fit.py` | no |
| ... plus the notes over one beat, weights learned | 64 to 69.5 | fast, `fit.py` | no |
| notes over **one** beat, weight 0.2 to 0.8 | 64 to 68 | fast, `sweep1.py` | no: Genesis and Plastic People fall |
| the count slower to change its mind (gain 0.25 to 1, jump 0.03% to 3%), with the one-beat notes | 66 to 68 | fast, `sweep1.py` | no |
| notes over **two** beats, 0.2, with other weights around it (144 settings) | up to 72.4; 71.4 with notes alone | fast, `sweep2.py` | basis of the candidate |
| the song's own profile, learned live (48 settings with it on) | 45 to 72 | fast, `adapt.py` | no |
| notes 0.2 and kick 0.5 | 70.6 | exact | no |
| **notes 0.2, kick unchanged** | **71.1** | exact and grade 1 | **yes** |
| with kick 0.5, notes 0.1 / 0.3 / 0.4 | 70.0 / 69.4 / 68.9 | exact | no: above 0.2 Plastic People falls |
| check | **81.7** (production 72.4) | check | frozen |

Fitted on the open songs: the weight 0.2 and the length of two beats. The ceiling of any count on our beats, re-chosen
every 16 beats, is 91 on the open songs (`diagnose.py`).

## What is still open

- **Piece of My Heart (25)** cannot be fixed here: its beats are played every other one (ceiling 31).
- **Roadgame**: the count is one beat late from 122 s to 163 s and nothing here changes it. Not explained. It is the
  next thing to look at, then Genesis (44, half a bar off in two passages) and Come Together (55).
- **Plastic People and Genesis** have few chords or changes on the 3: a weight that drops when the notes of the song say
  nothing (NOTES no stronger every 4 beats than elsewhere) is the next formula to try.
- Not verified: the cost on the Raspberry Pi; the lights.
