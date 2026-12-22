# Findings of run `2026-12-22_bar_snare_without_low`: `bar_position` (2026-12-22)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found

1. **A kick with a bright sound on top was read as a snare.** On Roadgame from 114 to 163 s the snare evidence was
   higher on beats 1 and 3 (+0.49 to +0.61) than on 2 and 4 (-0.20 to -0.39), so the count sat one beat late.
2. **Taking the low hit off the snare evidence helps well beyond Roadgame:** 72.8 -> 74.8 on the open songs (grade),
   **82.4 -> 85.3 on the check songs** (check). 13 of the 20 songs are better, 4 equal, 3 lower. No other signal moved.
3. **The gain leans on a few songs:** Bohemian Rhapsody +15.4, Roadgame +14.8, Hotel California +5.2, Stayin' Alive +5.0.
   Without Bohemian Rhapsody the check songs still gain 1.5. The losses are Genesis (-2.3), Pumped Up Kicks (-0.6) and
   Sugar (-0.2).
4. **Roadgame is only partly fixed** (66 -> 80). The count is still one beat late from 113 to 133 s: the snare evidence
   stays a little higher on 1 and 3 there (-0.07 against -0.37).
5. **A soft limit on one beat's evidence adds a little on its own** (73.3 to 73.5) and more with the change above (74.8
   against 73.9): one very loud hit no longer outweighs several beats.

## The mathematics

At each beat production measures how strong the low, middle and treble hits are, and turns each into "how unusual for
this song", in spreads:

```
z(x) = (x - usual x) / usual spread of x           over about the last 64 beats
```

**The snare evidence B**, which speaks for beats 2 and 4 when positive and for 1 and 3 when negative:

```
before:  B  = z(mid) + 0.5 z(high)

now:     B0 = z(mid) + 0.5 z(high) - 1.0 * max(0, z(low))
         B  = 1.5 * tanh( B0 / 1.5 )
```

In words: an unusually strong low hit at the same beat is taken off, because a snare has little low end and a kick has
a lot. A weak low hit (z below 0) changes nothing. `tanh` leaves small values as they are and bends large ones, so B
stays between -1.5 and +1.5.

**The rest is production's**, with C the change of sound and notes, and L = 0.3 z(low):

```
e = ( -B + C + L,  B,  -B - C,  B )                for positions 1, 2, 3, 4
position = the best of  S + beats ahead + 8 * memory         (run 2026-12-22_bar_downbeat_memory)
```

**The truth:** the beat numbers on which two downbeat trackers agree. **The grade:** the share of those beats with the
right number.

## One moment, worked through

Roadgame, beat at 138.76 s (`moment.txt`). The truth says 3; production said 4.

| Quantity | Value |
|---|---|
| z(low), z(mid), z(high) | 1.27, 0.96, 1.07: everything is loud together |
| B before | 0.96 + 0.5 x 1.07 = 1.50: "a snare, so 2 or 4" |
| B0 now | 1.50 - 1.27 = 0.22 (before rounding) |
| B now | 1.5 x tanh(0.22 / 1.5) = 0.22: says almost nothing |

The next beat of this kind, 139.76 s (truth 1), goes from 0.66 to -0.61: it now speaks for 1 or 3.

## What was tried

Mean of the 10 open songs, exact beat-level replay (`sweep.py`, `sweep2.py`). Production replays at 72.8.

| Family | Score | Kept? |
|---|---|---|
| Take off g x z(low), weak low hits included, g 0.1 to 1 | 72.6 to 73.9 | no: 71.0 without look-ahead at g = 1 |
| Take off only the strong low hits, g 0.3 to 2 | 72.7 to 74.2 | yes, g = 1 |
| Ignore the snare when the low hit passes a threshold | 71.0 to 73.2 | no |
| Another weight for the treble | 72.5 to 72.9 | no |
| Soft limit alone, 0.5 to 2 | 73.1 to 73.5 | with the first |
| **Both together**, g 1 to 1.5, limit 1 to 2 | 74.5 to 75.0 | **g = 1, limit 1.5: 74.8** |
| **Grade 1** | **74.8**, gate passed | |
| **Check** | **85.3** (production 82.4), gate passed | |

Two constants were fitted; the score is flat around them. The top (75.0) was not taken. Choosing the setting on nine
songs and scoring the tenth gives 73.6. Without the look-ahead the kept rule replays at 73.0 against 71.6.

## What is still open

- Roadgame 113 to 133 s, Genesis (45) and Come Together (55).
- Piece of My Heart (25) depends on its beats, not on the count.
- Not verified: the Raspberry Pi cost, the lights, a true real-time version (the clues still read up to two beats ahead).
