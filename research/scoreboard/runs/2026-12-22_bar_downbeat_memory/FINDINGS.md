# Findings of run `2026-12-22_bar_downbeat_memory`: `bar_position` (2026-12-22)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found

1. **The beats keep in step with the bars; it is the count that changes its mind.** On Roadgame (52 to 212 s), Genesis
   (40 to 178 s) and Message In A Bottle (89 to 285 s), our beats stay at a constant distance from the truth's beat 1.
   Yet the count moves to a wrong position for a whole passage, then comes back (`passages.py`, `diagnose.py`).
2. **The counter forgets too fast.** It allows a 1% chance per beat that the count jumped. That keeps every wrong
   position at most about 6 points behind the right one, and one clear beat is worth up to 3.
3. **A memory of about 64 beats (16 bars) helps a little:** 71.1 -> 72.8 on the open songs (grade), 81.7 -> 82.4 on the
   check songs (check). Over the 20 songs, 10 are better, 3 equal, 7 lower. The gain sits on Message In A Bottle
   (+11.8) and Stayin' Alive (+8.9); the largest loss is Where Is My Mind (-3.7). Every other signal is equal.
4. **It helps more without the look-ahead:** 68.5 -> 71.6 on the open songs, slightly above what production reaches with
   it today (71.1). This is an offline replay on the songs used for tuning, not checked. It still counts beats planned
   with the look-ahead, and each beat's clues still read up to two beats after it, so it is not yet a real-time score.
5. **Too much memory is as bad as too little.** A plain fading sum scores 67.7 at 8 beats, 72.5 at 32, 62.9 at 256.
6. **It does not fix Roadgame.** From 114 to 163 s there is no steady kick or snare, and the treble and middle hits fall
   on beats 1 and 3, where the rule expects them on 2 and 4. The evidence itself is wrong there for 49 s.

## The mathematics

Production's clues are unchanged. At each beat they give an evidence `e(p)` for each position p = 1 to 4, between -3 and
+3 (snare for 2 and 4, a change of sound or chord for 1, the kick a little for 1; see run `2026-12-09_bar_profile`).

**Step 1, production's score.** It moves on by one position at each beat, allows a jump, then adds the evidence:

```
S(p) <- log( 0.99 * exp(S(p-1)) + (0.01 / 3) * sum over the other positions of exp(S) ) + e(p)
```

**Step 2, the habit (new).** The fading mean of the evidence each position received, moved on with the count, no jump:

```
H(p) <- (1 - 1/64) * H(p-1) + e(p) / 64
```

64 is the memory in beats: after 64 beats an old clue counts for about a third. Positions wrap: before 1 comes 4.

**Step 3, the beats already heard ahead** (production's): half of the evidence of each beat to come, shifted back.

```
A(p) = 0.5 * sum over k = 1, 2, ... of e_k(p + k)
```

**Step 4, the position shown:**

```
before:  the p with the largest  S(p) + A(p)
now:     the p with the largest  S(p) + A(p) + 8 * H(p)
```

Where the beats run at double speed, the same is done on eight states; the weight is 16, because each state then
receives evidence every other beat only. If the beats skip or insert one, H moves by the same step as S. A new count
(2.5 s without a beat) empties H.

**The truth:** the beat numbers on which two downbeat trackers agree. **The grade:** the share of those beats with the
right number.

## One moment, worked through

Message In A Bottle, beat at 106.35 s. The truth says 4; production said 1 (`moment.txt`).

| | position 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| S + A | **-0.91** | -4.32 | -3.26 | -2.06 |
| H, the habit | -0.28 | 0.33 | -0.39 | 0.39 |
| S + A + 8 H | -3.12 | -1.72 | -6.36 | **1.04** |

For position 4: -2.06 + 8 x 0.39 = 1.06 (1.04 before rounding H). The recent beats slightly prefer 1; the last 16 bars
clearly prefer 4.

## What was tried

Mean of the 10 open songs, exact replay of production's code beat by beat (`beatlab.py`: the same position on every
beat). "No look-ahead" leaves A out.

| Family (`memory.py`, `sweep2.py`) | Score | No look-ahead | Kept? |
|---|---|---|---|
| Production | 71.1 | 68.5 | |
| Smaller chance of a jump, 0.3% to 0.001% | 71.5 to 68.7 | 69.7 to 67.6 | no |
| Plain fading sum instead of S, memory 8 / 24 / 32 / 64 / 256 beats | 67.7 / 72.1 / 72.5 / 70.9 / 62.9 | 63.7 / 71.4 / 70.9 / 69.6 / 61.9 | no: loses Sucker for Pain |
| S plus habit, 48 to 96 beats, weight 6 to 12 | 72.3 to 72.8 | 71.0 to 71.6 | **64 beats, weight 8: 72.8 / 71.6** |
| Habit plus new weights for the clues | up to 73.4 | up to 72.0 | no, see below |
| Weight of the beats ahead 0.35 to 1, clip 2 or 4, with the habit | 72.1 to 72.7 | 71.1 to 71.6 | no |
| **Grade 1** | **72.8** | | gate passed |
| **Check** | **82.4** (production 81.7) | | gate passed |

Choosing the setting on nine songs and scoring the tenth: 72.3 with the habit alone, 67.7 when the clue weights are
retuned too. That is why the weights were left alone. Two constants were fitted (64 and 8).

## What is still open

- **Roadgame 114 to 163 s**: hits on 1 and 3 read as a snare. Next idea: count a middle hit as a snare only where the
  low end does not rise with it (there, low and treble rise together on 1 and 3).
- **Where Is My Mind (-3.7)** is not explained.
- **A real-time version** has to give the clues that need later beats (the change of sound: one beat, of notes: two)
  one or two beats late, through H and S. Not built.
- Piece of My Heart (25) depends on its beats, not on the count. Raspberry Pi cost not measured.
