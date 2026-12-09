# Findings of run `2026-12-08_beat_strength_decay`: `beat_strength` (2026-12-08)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **Counting a held low note half gains a little, on both sets of songs.** Weighting each low rise by how much of
   it has died away 100 ms later: 77.0 -> 77.6 on the open songs and 78.5 -> 79.2 on the check songs (grade and
   check). Small, but the same on both sets, and on the check songs 7 are better, 2 equal, 1 lower by 0.5
   (Flashback). The gate passed: every other signal is exactly equal.
2. **It does what it is meant to on drum-less passages, but only halfway.** On Sweet Child O' Mine's guitar intro
   (truth 0, no drums) the values at three beats go from 0.80 / 0.34 / 0.45 to 0.83 / 0.26 / 0.31 (live recording).
   A held note now counts half, which is 3 dB lower, and the map spreads 17 dB over 0 to 1: at most 0.18 lower.
   Full hits of the band (69 s) stay at 1.00: their low level falls by 52% to 56% in 100 ms.
3. **Removing held notes completely costs more than it gains.** Counting a held note as nothing (MIX = 1) gives 76.9
   at best (offline), under production's rule (77.1). Sucker for Pain loses 7 points: its 808 kicks are long low
   notes that do not die away in 100 ms, so a strict test throws real kicks away. A hard "keep or drop" test (as the
   kick finder does) is worse still, 75.6 at best and 53.6 at worst.
4. **Looking later than 100 ms is worse.** 6 ticks (100 ms) beats 9 (150 ms, the kick finder's delay), 12 and 18
   ticks in every family: by 150 ms the next note or hit has often started, and the low level is up again.
5. **Most of the gain is on songs where bass or guitar ring under the drums**: Genesis +5.3, Come Together +3.9,
   You Know I'm No Good +1.6, Plastic People +1.4 (open); Sugar +2.3, Nobody Rules the Streets +2.1, Hotel California
   +1.6 (check). The loss is Another One Bites The Dust (-4.1), whose truth is nearly constant (99% of its beats at
   1, so its score is noise, run `2026-12-04_beat_strength`), and Sucker for Pain (-1.6, finding 3).
6. **Surprise: the map of production could be retuned for about as much.** With production's own rule (no decay), a
   map that reads 0 at 12 dB under the reference instead of 20 dB gives 78.5 against 77.1 offline on the open songs;
   with that map the decay adds nothing more (78.4). The map was chosen in the first run only among -40, -30 and -20
   dB, with a whole-song reference. Not graded, not checked: a separate idea (M22 in the work list).

## The mathematics

Everything is measured when the audio arrives (5 s before the speakers) and valued when the speakers reach it.
Steps 2 to 4 are those of production (`music/BeatStrengthSignal.py`); only step 1 is new.

**Step 1, the low onset of tick k, weighted by how much of it dies away.** First the rise and the level of the four
lowest bands:

```
r(k) = dE_0(k) + dE_1(k) + dE_2(k) + dE_3(k)          rise of the low end this tick (only rises count)
L(k) = E_0(k) + E_1(k) + E_2(k) + E_3(k)              level of the low end this tick
```

`E_b(k)` is the level of band b at tick k (the front end's mean magnitude; band 0 is centred near 100 Hz, band 3 near
380 Hz) and `dE_b(k) = max(0, E_b(k) - E_b(k-1))`. Then how much of the hit's peak is gone 100 ms later:

```
P(k)    = max( L(k), L(k+1), L(k+2) )                 the level at the hit's peak (a hit takes a tick or two to peak)
died(k) = clip( 1 - L(k+6) / P(k), 0, 1 )             share of that peak gone 6 ticks (100 ms) later
w(k)    = min( 1, died(k) / 0.3 )                     0 for a note that holds, 1 once 30% or more is gone
x(k)    = 10 * log10( r(k) * (0.5 + 0.5 * w(k)) + 1e-6 )      in dB
```

In words: a rise whose low end has fallen by 30% or more 100 ms later is a hit and counts fully; a rise that holds
counts half (3 dB less); in between, evenly. The constants: AFTER = 6 ticks (100 ms), the time a kick or a snare body
takes to fade by a third, while a bass note keeps most of its level; FULL_DIED = 0.3; MIX = 0.5, how much a held note
loses (half). x(k) is known 100 ms after the audio arrives, well inside the 5 s look-ahead.

**Step 2, the held level, for the reference.** The largest x over the last half second: `h(k) = max{ x(j) : j within
the last 0.5 s }`.

**Step 3, the reference: the song's loud hits.** Each h(k) is counted in a histogram of 0.5 dB bins (-60 dB to
+40 dB) whose counts fade with a time constant of 60 s; `ref` is the level under which 95% of its weight lies. By the
time an instant reaches the speakers, the histogram already holds the 5 s that follow it.

**Step 4, the value at speaker time.** For the instant e reaching the speakers, the largest x within 4 ticks (67 ms)
either side, placed under the reference:

```
m(e)  = max{ x(j) : e - 4 <= j <= e + 4 }
value = clip( (m(e) - ref + 20) / 17, 0, 1 )          20 dB or more under the loud hits reads 0, 3 dB under reads 1
```

**The truth it is compared with** (Demucs drum stem, `research/analyzer_trials/add_salience.py`): the drum stem's
RMS level in dB, its largest value within 60 ms of each beat, placed under the 95th percentile of the whole song's
level held 0.5 s, 28 dB under reads 0 and 6 dB under reads 1. **Where they differ:** the truth hears the drums alone,
the candidate hears the whole mix's low end; the decay weight is a way of guessing "drum" from the mix (a drum dies
away, a note holds), and it guesses wrong on long 808 kicks and on short plucked bass notes.

**The grade.** The value at the frame of each truth beat (main beats, outside no-beat stretches) is correlated with
the truth's strength (Pearson); one number per song, averaged.

## One moment, worked through

Sweet Child O' Mine, `tune_decay.py moment soft 6 0.3 0.5` (offline replay; the live recording beside it). The
reference here is about 34.8 dB.

| Beat | Truth | Largest low rise near it | Low level: peak -> 100 ms later | died | weight | x | value before -> now (live) |
|---|---|---|---|---|---|---|---|
| 25.22 s, guitar intro | 0 | 28.4 dB | 2359 -> 2148 | 0.22 | 0.5 + 0.5 x 0.22/0.3 = 0.87 | 28.4 + 10 log10(0.87) = 27.8 dB | 0.80 -> 0.77 (0.83) |
| 25.71 s, same | 0 | 20.6 dB | 2166 -> 2090 | 0.04 | 0.57 | 18.2 dB | 0.34 -> 0.20 (0.26) |
| 26.18 s, same | 0 | 22.4 dB | 2060 -> 1965 | 0.05 | 0.58 | 20.0 dB | 0.45 -> 0.31 (0.31) |
| 69.54 s, full band | 1 | 33.9 dB | 5543 -> 3033 | 0.52 | 1.00 | 33.9 dB | 1.00 -> 1.00 (1.00) |

For the beat at 25.71 s: m = 18.2 dB is 16.6 dB under the reference, so value = (-16.6 + 20) / 17 = 0.20. The guitar
note keeps 96% of its low level after 100 ms, so it counts only a little more than half. The note at 25.22 s has
fallen by 22%, close to a hit's 30%, and is barely lowered: a plucked low guitar note does die away somewhat. Replay
and live differ by up to 0.06 early in the song: the live histogram is fed with a trailing hold, the replay with a
centred one.

## What was tried

Mean correlation x100 over the 10 open songs. Offline replay `tune_decay.py` (sweep named) on the capture of run
`2026-12-01_kick_false_alarms`, unless marked grade or check. Production's rule replays at 77.1 (graded 77.0).

| Family (sweep) | Formula that changes | Best score | Kept? |
|---|---|---|---|
| Hard gate (`sweep`) | the rise counts only if the low end fell by c or more after AFTER ticks (c 0.1 to 0.5, AFTER 6 to 18) | 75.6 (6 ticks, c 0.1) | dropped: throws real long kicks away |
| Soft weight, full removal (`sweep`) | x = r * min(1, died / c) | 76.9 (6 ticks, c 0.3) | dropped: Sucker for Pain -7 |
| Subtract the held part (`sweep`) | r - mix * max(0, L(k+AFTER) - L(k-1)) | 77.0 (6 ticks, mix 0.5) | dropped: no gain |
| Soft weight, held note counts (1 - MIX) (`sweep2`) | x = r * ((1 - MIX) + MIX * min(1, died / c)), MIX 0.5 to 1, c 0.3 to 1, AFTER 4 to 9 | **77.7** (6 ticks, c 0.3, MIX 0.5) | **kept** |
| Share of the rise, not of the level (`sweep2`) | died = (P - L(k+AFTER)) / (P - L(k-1)) | 77.6 (6, c 1.0, MIX 0.5) | dropped: same, more complex |
| Around the kept rule (`sweep3`) | peak over 0 / 1 / 4 ticks; bands 0-2 / 0-4 / 0-5; window 30 / 100 ms | 77.7 / 77.8 / 77.7; 76.7 / 77.0 / 76.4; 77.2 / 78.2 | kept production's (bands 0-3, 67 ms) |
| Map, both rules (`fair_map.py`) | floor -12 / -15 / -20 dB, full -3 / -6 dB | production rule 78.5 at -12/-3; decay 78.5 at -15/-3, 78.4 at -12/-3 | not taken: a separate idea, the decay adds nothing there |
| **Candidate, grade 1** | kept rule, live | **77.6** (open; production 77.0), gate passed | |
| **Candidate, check** | same | **79.2** (check; production 78.5), gate passed | |

Fitted constants: AFTER (4 and 6 ticks within 0.1 point; 9 ticks 0.5 lower), FULL_DIED (0.3 and 0.5 within 0.2), MIX
(0.5 best; 0.75 is 0.2 lower, 1.0 is 0.5 lower). The rule was chosen among about 150 offline variants on 10 songs; the
check, which held at +0.7, is what says it is not chance. One grade only, within 0.1 of the replay.

## What is still open

- **The map (M22).** Reading 0 at 12 dB under the reference instead of 20 dB gave production's rule +1.4 offline on
  the open songs. It should be its own run: grade once, check once.
- **Long 808 kicks.** A kick that rings like a bass note cannot be told from one by its decay. Pitch might (an 808
  glides down, a bass note stays), untested.
- **The truth is one model's opinion** (accepted by the owner on 2026-12-04), and it is at its top value on most
  beats: the gain is measured on few weak beats per song.
- **Not measured on the Raspberry Pi.** On this PC the whole listener step was 0.685 ms against 0.690 ms for
  production (noise). The candidate adds a 7-entry ring and a few multiplications per tick.
