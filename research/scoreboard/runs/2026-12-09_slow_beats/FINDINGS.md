# Findings of run `2026-12-09_slow_beats`: `beat` (2026-12-09)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **On slow songs heard at double speed, playing every other beat fixes them.** `beat` 90.3 -> 93.6 on the open
   songs and 90.7 -> 94.9 on the check songs nobody tuned on (grade and check). The four doubled slow songs: Sucker for
   Pain 66 -> 98, Where Is My Mind 65 -> 93, Hotel California 71 -> 87, Come Together 71 -> 83. Fourteen songs do not
   move at all. Gate passed; `bar_position`, which counts these beats, rises too (65.3 -> 68.0 open, 71.5 -> 71.9
   check).
2. **Which half to keep is told by the high bands, not by loudness.** The right half of the beats carries more rise in
   bands 20 to 31 (hats, snares, cymbals) on all four songs where it matters: Sucker for Pain 2.32 against 1.41 (log
   of the rise), Come Together 1.80 against 1.71, Message In A Bottle 2.31 against 2.10, Piece of My Heart 1.81 against
   1.55 (`tune_slow.py parities`). The low bands point the wrong way on Sucker for Pain (3.01 on the wrong half, 2.78 on
   the right one): its 808 kicks fall between the beats the truth taps. That is why "keep the louder half" failed in
   run `2026-12-04_octave_backbeat` (M15). Chosen live by this rule, the half is as good as choosing it with the answer
   known (93.6 against 93.3 offline).
3. **The right half does not change within a song.** Keeping the same half of production's beats for the whole song
   gives Come Together 93 and Sucker for Pain 98, the wrong half 11 and 0 (`tune_slow.py look`). The planner's beats
   keep their order across the song, so once the half is found it stays right.
4. **When to halve: the octave judge, smoothed, is enough; the bass test adds little.** The judge
   (`music/TempoOctaveJudge.py`) already says "half" on these songs; averaged over 15 s it holds more than half of the
   time on Come Together (80% of the song), Sucker for Pain (94%), Plastic People (51%) and Piece of My Heart (90%).
   Plastic People is not touched, because its beats run at 124 BPM, under the 140 BPM bound. The bass-change test of
   run `2026-12-08_bpm_harmonic_rhythm` (M14, M21) would spare Piece of My Heart, but adds only +0.8 offline (94.4)
   and needs a second spectrum every tick; not used.
5. **The price: the really fast Piece of My Heart now plays every other beat** (90 -> 78), as its `bpm` has been halved
   since 2026-12-04; Bohemian Rhapsody loses 2.1 (check song, not looked into). You said on 2026-12-04 that a beat on 1
   and 3 at a fast tempo is the same for the choreography; the grader counts it as missing half the beats.
6. **Cost: small.** One after the other on Come Together (90 s), production 0.65 to 0.72 ms a listener step, candidate
   0.73 to 0.74 ms (`bench.py`). The grade's cost line said +110%, measured while five songs were being recorded at
   once: noise. Not measured on the Raspberry Pi.

Surprise: Come Together stays at 83 although the right half would give 93: the judge says "half" only 80% of the song,
and during the rest the beats stay doubled.

## The mathematics

Everything below runs when the audio arrives (5 s before the speakers), inside the beat planner
(`music/BeatPlanner.py`), at the moment a planned beat is committed (about 3 s after its audio was heard).
The onsets, the period, the chain of beats and the playing at speaker time are production's, unchanged.

**Step 1, how sure the judge is that the song is doubled.** The judge says "half" or not after each tempo sweep. Its
running share over about 15 s:

```
h(k) = 1 if the judge says "half" at tick k, else 0
H(k) = H(k-1) + ( h(k) - H(k-1) ) / (15 s x 60)
```

`k` counts ticks (60 a second). `H` is between 0 and 1: 0.8 means "half" was said about 80% of the last 15 s.
Why smooth: the judge changes its mind from sweep to sweep; acting on each sweep halves Come Together less often.

**Step 2, the high-band rise of each planned beat.** For beat i at tick b_i:

```
f_i = log10( max over |k - b_i| <= 3 of ( dE_20(k) + dE_21(k) + ... + dE_31(k) ) + 0.001 )
```

`dE_b(k)` is how much band b rose at tick k (production's `dE`, rises only; bands 20 to 31 are the top of the
spectrum, hats, snare crack and cymbals). The window of 3 ticks (50 ms) either side absorbs small timing errors.
The logarithm keeps one very loud crash from deciding alone.

**Step 3, which half carries the beat.** The beats are numbered as they are committed; beat i belongs to half
`j = i mod 2`. Each half keeps a running mean of its f over about its last 16 beats:

```
M_j = M_j + ( f_i - M_j ) / 16           (the first beat of each half sets M_j = f_i)
keep = 0 if M_0 >= M_1 else 1
```

**Step 4, the decision.** With `T(b_i)` the planner's beat period at that beat, in ticks:

```
halve = H(b_i) > 0.5  and  3600 / T(b_i) >= 140 BPM
beat i is played unless ( halve and j != keep )
```

A beat left out is never queued, so the phase and tempo handed to `bar_position` (`BeatPlanner.phase_and_bpm`) follow
the beats played, and `bar_position` counts them in fours instead of its eight-beat count for doubled beats.

Constants: 15 s and 0.5 (5 s or 15 s give the same 93.6; 30 s gives 93.3; a share of 0.3 or 0.7 is lower),
bands 20 to 31 (16 to 31 and 24 to 31 within 0.1), 16 beats (8 and 32 within 0.2), 140 BPM (the judge's own bound,
not tuned).

**The truth it is compared with.** `beats.t`: the main beats where two beat trackers agree or the owner checked,
outside no-beat stretches. A beat played within 50 ms of a truth beat is a hit; the score is the balance (F1) of
"found" and "right". At double speed every truth beat is found and half the beats played are wrong (F1 about 67);
with the right half kept, both are right; with the wrong half, nothing is.

## One moment, worked through

Sucker for Pain at 60 s (`tune_slow.py moment 11`, offline replay of the same rule; the live grade matches it song for
song to the decimal). Production plays a beat every 0.35 s (171 BPM); the truth's beats are every 0.71 s (84.5 BPM).
H is 0.77 to 0.81: the judge has said "half" about 80% of the last 15 s, so halve = yes. The running means are
M_0 = 1.46 and M_1 = 2.45: half 1 is kept.

| Beat | Time | Half | High-band rise | f = log10 | Played? | Nearest truth beat |
|---|---|---|---|---|---|---|
| 168 | 60.100 s | 0 | 118.7 | 2.07 | left out | 349 ms away |
| 169 | 60.450 s | 1 | 452.9 | 2.66 | **played** | 19 ms |
| 170 | 60.800 s | 0 | 19.5 | 1.29 | left out | 331 ms |
| 171 | 61.167 s | 1 | 248.3 | 2.40 | **played** | 16 ms |
| 172 | 61.533 s | 0 | 86.8 | 1.94 | left out | 351 ms |
| 173 | 61.883 s | 1 | 417.5 | 2.62 | **played** | 13 ms |

At beat 169 (unrounded M_1 = 2.454 before it): M_1 = 2.454 + (2.66 - 2.454) / 16 = 2.467, still far above M_0. Every beat played is a hit; every beat left out was a false beat, halfway between two true ones.

## What was tried

Offline replay (`tune_slow.py replay`) on the 10 open songs, using production's recorded beats and the captures of runs
`2026-12-04_beat_lookahead` and `2026-12-08_bpm_harmonic_rhythm`; production replays at 90.3 (its grade).

| Variant | Score (open) | Kept? |
|---|---|---|
| production | 90.3 | baseline |
| judge's "half" at each beat, half chosen by bands 20-31 / 16-31 / 24-31 / 10-31, 8 to 32 beats | 92.0 to 92.7 | no: the judge flickers |
| same with the half chosen knowing the answer | 93.3 | the bound for this "when" |
| judge's "half" averaged 5 s / 15 s / 30 s, share > 0.3 / 0.5 / 0.7 | 92.2 to 93.6 | **15 s, 0.5: 93.6** |
| + bass parity veto (M14's measure) >= 0.65 / 0.70 / 0.75 | 94.4 / 94.2 / 92.5 | no: +0.8 for a second spectrum per tick, chosen on two songs against two |
| **grade 1** (live candidate) | **93.6**, gate passed (`bar_position` 65.3 -> 68.0) | |
| **check** | **94.9** (production 90.7), gate passed (`bar_position` 71.5 -> 71.9) | |

## What is still open

- **Come Together stays at 83** (93 possible): the judge does not say "half" for 20% of the song. A stickier
  decision (30 s, share > 0.5) gives Come Together 86 but Piece of My Heart 74.
- **Piece of My Heart is halved** (90 -> 78 on `beat`), as its tempo already is. Telling it from a doubled slow song is
  M14/M21: the bass-change test spares it offline, at the cost of a bass spectrum in the front end.
- **Bohemian Rhapsody -2.1** (check song): not looked into, since the check songs are not for tuning.
- **Not measured on the Raspberry Pi**; nobody has seen the halved beats drive a light. On a song the judge halves by
  mistake, the lights would flash on every other beat.
