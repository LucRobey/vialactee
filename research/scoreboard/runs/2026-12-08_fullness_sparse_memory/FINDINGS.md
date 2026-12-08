# Findings of run `2026-12-08_fullness_sparse_memory`: `fullness` (2026-12-08)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **Reading the memory 4 times a second gives the same signal.** Graded on the ten open songs: 93.1 for production
   and 93.1 for the candidate, every song equal to the tenth of a point. On the ten check songs: 87.6 against 87.7;
   the largest move is Where Is My Mind, 83.1 -> 82.8. The gate passed on both sets. (Grade 1 and the check.)
2. **The value hardly moves.** Replayed on the recordings of the open songs, it differs from production's by 0.0001
   on average (on a scale where 1 is "all eight octaves busy"), and by 0.13 at most, for an instant. On Piece of My
   Heart the largest difference, 0.12, comes 24 s into the song, while the memory is still young. (`bench_fullness.py`.)
3. **Why:** the usual level of each octave is read on a grid of 1 dB from a memory with a half-life of 60 s. Between two
   reads a quarter of a second apart the memory changes by about 0.3% of its weight, which almost never moves a level
   across a 1 dB step.
4. **The memory's cost falls by two-thirds; the signal's by a third.** On this PC, per tick: memory 22 -> 7 millionths
   of a second, the whole signal 41 -> 27. Reading every 6, 15 or 30 ticks costs the same (27.7, 27.3, 27.3): what is
   left is adding each tick's levels to the memory (a loop over the 8 octaves), measuring the arriving octaves (12)
   and writing the slot (9). The scoreboard timed the whole listening step at 0.585 ms for production and 0.562 ms
   for the candidate (-4%).
5. **Reading once a second starts to show** (every 60 ticks: offline 91.66 against 91.78, Piece of My Heart -0.7),
   so a quarter of a second keeps a margin.

## The mathematics

What `fullness` measures does not change (`music/FullnessSignal.py`): the power of the 32 bands is shared out over 8
octaves, put in dB, averaged over 0.5 s; each octave counts as busy according to how far it is under its usual loud
level `U_o`:

    busy_o   = clip( (L_o − U_o + 18) / 12 + 0.5 , 0 , 1 )
    fullness = (1/8) · Σ_o busy_o

- `L_o`: the level of octave o (dB) at the instant the speakers play;
- `U_o`: its usual loud level (dB), read from the memory;
- `18`, `12`: busy from 24 dB under the usual level, fully from 12 dB under.

The memory is a histogram per octave: `H_o[c]` is how much time the octave's level spent in the 1 dB cell c
(from −100 dB). Production, on every heard tick of length dt (at most 0.1 s):

    H_o  ←  H_o · 0.5^(dt / 60)          fade: sound heard 60 s ago counts half
    H_o[cell(L_o)] += 1                  add what just arrived
    U_o  =  the level under which the octave stays 97% of the time (cumulative sum of H_o, first cell over 97%)
    U_o  ←  max(U_o, max_o' U_o' − 6)    no octave's usual level more than 6 dB under the highest

The candidate, on every heard tick:

    H_o[cell(L_o)] += 1                  add what just arrived (as before)
    D  ←  D + dt                         time gathered since the last read

and every 15 heard ticks (a quarter of a second at 60 ticks a second), and on the very first heard tick:

    H_o  ←  H_o · 0.5^(D / 60) ,  D ← 0
    U_o  =  as production (97%, then the 6 dB floor)

The only difference: the 15 values added since the last read are faded once with the whole stretch instead of
tick by tick, so they weigh at most 0.5^(0.25/60) = 0.997 of what production gives them, and `U_o` waits up to a
quarter of a second to take them into account.

The truth: the share of the eight octaves that are within 15 dB of their loud level over the whole song
(`research/truth/measures.py`, an exact measurement); graded as the correlation between the two curves where the music
is not quiet.

## One moment, worked through

Piece of My Heart, audio arriving at 65 s (tick 3900). The candidate read its memory one tick earlier.

    usual levels U (dB), both:   −30.5 −29.5 −27.5 −28.5 −24.5 −25.5 −27.5 −30.5
    levels now L (dB):           −37.1 −32.7 −33.8 −32.6 −32.5 −34.0 −37.5 −48.6
    first octave: (−37.1 − (−30.5) + 18) / 12 + 0.5 = 1.45 -> 1.0 (busy)
    last octave:  (−48.6 − (−30.5) + 18) / 12 + 0.5 = 0.49
    fullness = (7 × 1.0 + 0.49) / 8 ≈ 0.94 (on the slot the value written at that tick is 0.997, the instant 5 s
               earlier; the arithmetic above is the same formula on the levels just arrived)

Both usual levels are identical: the memory had not moved by a whole dB in the quarter of a second.

## What was tried

| Variant | What changes | Cost of the signal (µs per tick, this PC) | Score `fullness` | Source |
|---|---|---|---|---|
| production | read every tick | 40.9 | 91.78 offline, 93.1 graded | `bench_fullness.py`, grade 1 |
| read every 1 tick (same code as the candidate) | - | 42.2 | 91.78, identical values | `bench_fullness.py` |
| every 6 ticks | 10 reads a second | 27.7 | 91.78 | `bench_fullness.py` |
| **every 15 ticks** | 4 reads a second | **27.3** | **91.77 offline; 93.1 open, 87.6 check (production 87.7)** | bench, grade 1, check |
| every 30 ticks | 2 reads a second | 27.3 | 91.78 | `bench_fullness.py` |
| every 60 ticks | 1 read a second | 25.2 | 91.66 (Piece of My Heart −0.7) | `bench_fullness.py` |

The offline score is the correlation with the truth curve on the open songs, the way run `2026-11-30_fullness_bands`
replayed it; the grade (93.1) is the scoreboard's own number. Nothing was fitted: 15 is "a few times a second", and the
score is flat from 1 to 30.

## What is still open

- The remaining 27 µs per tick: 12 to measure the arriving octaves (a dot product, a logarithm and the 0.5 s average
  over 30 ticks, which could be a running sum), 9 to write the slot (a loop over the 8 octaves for the faint floor), 7
  for the memory (a loop over the 8 octaves). Each could be made cheaper by a few microseconds; none was part of this
  idea.
- The cost on the Raspberry Pi is not measured, for this signal or the others (the standing question in
  `research/OWNER_QUESTIONS.md`).
