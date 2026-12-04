# Findings of run `2026-12-04_beat_strength`: `beat_strength` (2026-12-04)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **A live rule follows the truth well, but the truth is one tool's opinion.** The candidate scores 77.0 on the open
   tracks and 78.5 on the check tracks (a correlation of 0.77 and 0.785 with the truth value, beat by beat). It held
   on the tracks nobody tuned on. But the truth's beat strength is the level of the drum track of **one** separation
   model (Demucs) around each beat. The grader therefore grades it on "all truth" only: 0 of 20 tracks on checked
   truth. The work list said "checked where two beat trackers agree": that is true of the beat *times*, not of
   their strength. By the lab's rule, one-tool truth is not enough to propose. So the run is archived, and the
   choice goes to the owner (`research/OWNER_QUESTIONS.md`).
2. **The truth is at its top value most of the time.** On the open tracks, 58% (Piece of My Heart) to 99% (Another
   One Bites The Dust) of the beats read exactly 1.0; only Sucker for Pain has many weak beats (16% at 1). The map
   of the truth saturates 6 dB under the song's loud hits, so it mostly tells "drums hitting on this beat" from
   "drums quiet or absent". The correlation rests on the few weak beats. On Another One Bites The Dust the truth is
   constant (spread 0.01), so its score (44) is noise. Without that track the candidate scores 80.8 on the open
   tracks (offline replay).
3. **The kick region carries the truth.** Of the 32 bands, the rise of the four lowest (20 Hz to 500 Hz) predicts
   the drum track's level best: 71.7 before any scaling. All 32 bands give 68.5, the high bands alone 47.6 and the
   mid bands 44.5. The drum stem's level is mostly its kick and snare body. Measuring onsets ("how much did it
   rise") works better than measuring level (70.2 for the same bands' level).
4. **Scaling like the truth adds 5 points, and a live scale gets almost all of it.** Mapping the value under a
   reference the way the truth does (20 dB under reads 0, 3 dB under reads 1) brings 71.7 to 78.9 with a
   whole-song reference, which live code cannot have. A live reference, the 95th percentile of what has been heard
   so far with the 5 s look-ahead, gives 77.1. A simpler live reference (the loudest recent hit, slowly forgotten)
   gives only 71.6: at the start of a song it is too low.
5. **The value cannot be held from one of our beats to the next.** Holding the value of production's beat until
   the next one drops the score to 59.7. With the best timing and window it reaches 73.6. Our beats sit 18 ms
   before the truth's (median; 90% within 49 ms early to 13 ms late), and sometimes at the wrong tempo. So the
   candidate gives "how hard the drums hit around now", which at a beat is the beat's strength. It moves between
   beats: over all ticks it reads 0 4% of the time, 1 27% of the time, median 0.73.
6. **No signal already in production does this.** Read at the beats, `loudness` scores 67.6 (71.3 with the same
   60 ms window), `band_bass` 46.2, `kick_level` 37.4 and `kick` 19.4. The new value and `kick_level` agree only
   about 25% tick by tick (correlation 0.17 to 0.30 per track): they are different signals.

Surprise: `loudness`, a plain level, is already a fair stand-in (68). Most of what the truth grades is "are the
drums playing here at all".

## The mathematics

Everything is measured when the audio arrives (5 s before the speakers) and valued when the speakers reach it.

**Step 1, the low onset of tick k, in dB.** How much the four lowest bands rose since the last tick:

```
x(k) = 10 · log10( dE_0(k) + dE_1(k) + dE_2(k) + dE_3(k) + 10^-6 )
dE_b(k) = max(0, E_b(k) − E_b(k−1))
```

`E_b(k)` is the level of band b at tick k (production's `ingestion.multiband_fft_values`; mel bands, band 0 centred
near 100 Hz, band 3 near 380 Hz). `dE_b` is production's `self.dE`: only rises count. The 10^-6 keeps the logarithm
finite when nothing rises (x is then −60 dB). Why onsets and not levels: a drum hit is a sudden rise, while a held
bass note is a level with no rise (finding 3).

**Step 2, the held level, for the reference.** The largest x over the last half second:

```
h(k) = max{ x(j) : j within the last HOLD_S = 0.5 s }
```

This fills the gaps between hits, so the reference measures the hits and not the silences between them. The truth
does the same (it holds its drum level 0.5 s).

**Step 3, the reference: the song's loud hits.** Each h(k) is counted in a histogram of 0.5 dB bins from −60 dB to
+40 dB (200 bins). Every count fades with a time constant FORGET_S = 60 s, so one minute ago weighs e^-1 ≈ 0.37:

```
H_i ← H_i · exp(−Δt / FORGET_S)        for every bin i, each tick (Δt ≈ 1/60 s)
H_bin(h(k)) ← H_bin(h(k)) + 1
ref = the level under which REF_Q = 95% of the weight of H lies
```

The truth's reference is the 95th percentile of the held drum level over the *whole song*. Live code cannot know
the whole song. But by the time an instant reaches the speakers, the histogram already holds the 5 s that follow
it. The fading lets the reference follow a new song.

**Step 4, the value at speaker time.** For the instant e reaching the speakers, the largest x within WIN = 4 ticks
(67 ms) either side, placed under the reference:

```
m(e)  = max{ x(j) : e − 4 ≤ j ≤ e + 4 }
value = clip( (m(e) − ref − FLOOR_DB) / (FULL_DB − FLOOR_DB), 0, 1 )      FLOOR_DB = −20 dB, FULL_DB = −3 dB
```

In words: a hit 20 dB or more under the song's loud hits reads 0. One 3 dB or less under them reads 1. In between
the value grows evenly in dB. The window looks 67 ms into the future, which the look-ahead allows.

**The truth it is compared with** (`research/analyzer_trials/add_salience.py`, Demucs drum stem):

```
D(t)     = RMS level of the drum stem in dB (frames of 46 ms, hop 11.6 ms)
peak(b)  = max of D within 60 ms of beat b
R        = 95th percentile, over the whole song, of D held over 0.5 s
strength = clip( (peak(b) − R − (−28)) / (−6 − (−28)), 0, 1 )
```

**Where the two differ.** The truth reads the drum stem only, and the candidate reads the whole mix's low bands, so
bass notes and low guitar chords count too (see the moment below). The truth measures level, and the candidate
measures rise. The truth saturates 6 dB under its reference, and the candidate 3 dB under (fitted: −3 dB scored 2.4
points above −6 dB). The truth's reference knows the whole song, and the candidate's knows the past and 5 s ahead.

**The grade.** The value at the frame of each truth beat (main beats, outside no-beat stretches) is correlated
with the truth's strength (Pearson). That gives one number per track, and the numbers are averaged over the tracks.

## One moment, worked through

Sweet Child O' Mine, numbers from `tune_beat_strength.py moment` (offline replay; the live recording agrees to
two decimals except where noted).

The reference here is ref = 34.8 dB at 25 s (34.2 dB at 69 s).

| Beat | Truth | m (dB) | m − ref | value | live recording |
|---|---|---|---|---|---|
| 25.22 s, guitar intro, no drums | 0.00 | 28.4 | −6.4 | (−6.4 + 20) / 17 = 0.80 | 0.86 |
| 25.71 s, same | 0.00 | 20.6 | −14.2 | (−14.2 + 20) / 17 = 0.34 | 0.34 |
| 26.18 s, same | 0.00 | 22.4 | −12.4 | 0.45 | 0.45 |
| 69.54 s, full band | 1.00 | 33.9 | −0.4 | clipped to 1.00 | 1.00 |

Around the beat at 69.54 s, x ticks along at about 19 dB between hits, jumps to 30.9 dB at 69.517 s and peaks at
33.9 dB at 69.533 s. Because m looks 4 ticks either way, the value is 1.00 from 69.467 s to 69.600 s. It then
falls to 0.54 by 69.633 s.

The intro beats show the main weakness: with no drums at all (truth 0), the guitar's low notes rise in the low bands
and read 0.34 to 0.86. The 25.22 s beat differs between replay (0.80) and live (0.86). The live histogram is fed
with a trailing hold and the replay with a centred one, so early in a song their references differ by a fraction
of a dB.

## What was tried

All scores are mean correlations ×100 over the 10 open tracks. They come from the offline replay
`tune_beat_strength.py` (sweeps named below) unless marked "grade" or "check".

| Family (sweep) | Formula that changes | Best score | Kept? |
|---|---|---|---|
| Raw features (`sweep`) | level or rise of all, low, mid or high bands; kick stream; window 0 to ±100 ms | 71.7 (rise of bands 0–3 in dB, ±60 ms) | kept as the base |
| Same, other bands | rise of bands 0–7 / 0–1 / 0–5 | 69.9 / 69.0 / 70.5 | dropped |
| Same, level instead of rise | level of bands 0–3 in dB | 70.2 | dropped |
| Excess over bed (`sweep`) | level minus its minimum over 0.1–1 s | 25.6 at best | dropped: the bed rises with the drums |
| Blends (`sweep2`) | + 0.25–1 × kick stream dB, + 0.25–0.5 × all-band rise dB | 72.1 | dropped: under a point |
| Truth's map, whole-song ref (`sweep2`) | floor −40/−30/−20 dB, full −12/−6/−3/0 dB | 78.9 (−20 / −3) | the ceiling; not live |
| Truth's map, live falling ref (`sweep2`) | loudest recent hit falling 0.25–3 dB/s | 71.6 | dropped: too low at song start |
| Truth's map, heard percentile (`sweep3`) | q = 90/95/98, look-ahead 0/5 s, fading none/60/180 s | 77.1 (95, 5 s, 60 s) | **kept** |
| Held from beat to beat (`hold`) | value of our beat, switched 0–15 ticks early, window ±60–200 ms | 73.6 at best (59.7 plain) | dropped: our beats are early or at the wrong tempo |
| Production slots as stand-ins (`existing`) | loudness / band_bass / kick_level / kick read at the beats | 67.6 / 46.2 / 37.4 / 19.4 | the bar to beat |
| **Candidate, grade 1** | the kept rule, live | **77.0** (open), gate passed | |
| **Candidate, check** | same | **78.5** (check), gate passed | |

Fitted constants and how flat the score is around them. The percentile: 95 against 98 or 90 moves 0.3 and 0.8
points. Fading over 60 s or never: no difference. The map: −20/−3 is the best of 12 pairs (whole-song reference), −30/−3 is 0.7 lower
and −20/−6 is 2.4 lower. The window and the number of bands were chosen on the raw feature, before the map, and not
swept again with it: for raw features ±30 to ±100 ms are within 3 points, and four bands beat three or six by 0.6 and
1.2 points. One grade only, matching the replay to 0.1 point.

## What is still open

- **Checked truth.** Nothing here can be proposed while the strength truth comes from one separation model. A
  second drum separation (Open-Unmix already gives a second kick level for `kick_level`) could make the strength
  checked where the two agree. That is truth-building work, not a lab cycle. Asked in `research/OWNER_QUESTIONS.md`.
- **The truth saturates.** With 80% to 99% of beats at 1, the grade mostly measures "drums or no drums". A truth that
  saturates less (full at 0 dB instead of −6 dB) would grade the accent pattern of the drums (loud 2 and 4, softer 1
  and 3), which is probably what the lights want. That is a guess, untested.
- **Bass and guitar leak in.** The low bands rise on bass and guitar notes too (Sweet Child's intro reads up to 0.86
  with no drums). Untested idea: subtract the share of the rise that is sustained 150 ms later, as the kick finder's
  decay test does ("a kick must die away", run `2026-12-01_kick_false_alarms`).
- **Not held.** The slot's meaning says "the latest beat", but the value moves between beats. Holding it needs our
  beats on time. Since the owner prefers the lowest plausible tempo (M08), a held value would also skip every other
  beat at a halved tempo.
- **Not measured on the Raspberry Pi.** On this PC the whole listener step was 0.871 ms against 0.908 ms for
  production. The difference is noise: the candidate only adds work (a 200-bin cumulative sum and two short loops
  per tick).
