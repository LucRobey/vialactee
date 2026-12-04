# Findings of run `2026-12-04_bar_position`: `bar_position`, `beats_per_bar` (2026-12-04)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **Counting our own beats in fours gives the bar position on two beats in three of the check songs.** The candidate
   names the right position on 49.8% of the checked beats of the open songs and 65.9% of the check songs, where a
   random choice gets 25% and production gives nothing. Gate passed on both sets: no other signal moved.
2. **On steady songs it is nearly always right; where our beats are wrong it is near chance.** Check songs: Pumped Up
   Kicks 98, Palladium 97, Nightcall 96, Nobody Rules the Streets 85; Hotel California 20, Where Is My Mind 27,
   Bohemian Rhapsody 30. Open songs: Another One Bites The Dust 99, Sweet Child O' Mine 70; Piece of My Heart 16,
   Sucker for Pain 25. The weak songs are the ones where production's beats run at double speed (Come Together,
   Sucker for Pain, Hotel California and Where Is My Mind are the known doubled songs of work list M08) or slip.
3. **Production's beats, not the bar evidence, cost most.** Fed with the truth's own beats, the same rule scores 69.2
   on the open songs; fed with production's beats it scores 50.8 (offline replay, `tune_bar.py truthbeats` and
   `final_report`). On the open songs our beats step cleanly from one truth beat to the next 79% to 99% of the time,
   but on Come Together and Sucker for Pain only 54% to 56% (two of our beats per truth beat). A fixed count from the
   start of the song would reach only 50% on average, but the best phase chosen afresh every 16 beats would reach 79%:
   the count must be able to re-find the first beat, which is what the tracker does.
4. **The snare tells 2 and 4 from 1 and 3; a change of chord tells 1 from 3.** At the truth's beats on the open songs,
   the rise of bands 8 to 19 is +0.33 and +0.34 spreads above the song's mean on beats 2 and 4 and -0.30 and -0.37 on
   1 and 3 (9 songs of 10; Piece of My Heart is the reverse). The change of the spectrum's shape across the beat is
   +0.23 on beat 1 and -0.20 on beat 3. The kick (bands 0 to 3) is only slightly higher on 1 (+0.15) than on 3
   (-0.14). Without the chord change the score falls from 43.7 to 34.0: it is what places the "1".
5. **A template learned from the 32 bands does worse than the hand rule.** Learned on nine open songs and tested on
   the tenth, in turn: 43.0 against 50.8. It learns the same shape (lowest band on 1, every band above on 2 and 4, a
   change of spectrum on 1) with more noise.
6. **`beats_per_bar` was left empty on purpose, and that is why this run cannot be proposed.** All 20 truth songs are
   in 4/4 (both trackers agree on 17; the 3 conflicts are 2 or 8 against 4). A constant 4 would score 100 and say
   nothing; the procedure forbids writing a guess. But the run named `beats_per_bar` as a target, and the check
   requires every target to have a value, so the tool refuses a proposal. My mistake in opening the run: only
   `bar_position` should have been named.

Surprise: the check songs score 16 points higher than the open ones. Not fitted (nothing was tuned on them); the
check set simply holds more steady electronic and pop songs (Pumped Up Kicks, Nightcall, Palladium, Nobody Rules the
Streets) and the open set more of the songs our beats get wrong.

## The mathematics

**Step 1, when the audio arrives (every tick, 60 a second).** Three onset levels in dB from the rise of the bands
(`dE_b`, how much band b grew this tick, 0 if it fell), and the running sum of the log level of the middle bands:

```
low(k)  = 10 log10( dE_0 + ... + dE_3   + 1e-6 )      bands 0-3   (about 60 to 400 Hz: kick, bass)
mid(k)  = 10 log10( dE_8 + ... + dE_19  + 1e-6 )      bands 8-19  (the snare region)
high(k) = 10 log10( dE_20 + ... + dE_31 + 1e-6 )      bands 20-31 (cymbals, hats, the top of the snare)
Cum(k)  = sum over ticks i <= k of  ln( E_b(i) + 1e-4 )   for b = 4..25    (E_b: the level of band b)
```

Cum lets the mean spectrum over any stretch be read with one subtraction.

**Step 2, at each beat of production (speaker time).** The beat sits at the tick a that is reaching the speakers.
h is the usual beat interval in ticks: the median of the last 8 gaps between our beats, kept between 12 and 60.

```
LOW  = max of low(a-3 .. a+3)       (the largest within 50 ms either side)
MID  = max of mid(a-3 .. a+3)
HIGH = max of high(a-3 .. a+3)
x0   = (Cum(a-1) - Cum(a-h-1)) / h          mean log spectrum over the beat before
x1   = (Cum(a+h-1) - Cum(a-1)) / h          mean log spectrum over the beat after
CHG  = || (x1 - x0) - mean(x1 - x0) ||      how much the SHAPE of the spectrum changed (louder or softer overall
                                            does not count: the mean is taken away)
```

Each of the four is made "unusual or not": z(v) = (v - m) / s, where m and s are its running mean and spread over
the beats already played, each new beat weighing 1/64 (about the last 64 beats, 30 s at 128 BPM).

**Step 3, the evidence for each position.**

```
B = z(MID) + 0.5 z(HIGH)         snare-like: beats 2 and 4
C = 0.4 z(CHG)                   a new chord: beat 1 rather than beat 3
L = 0.3 z(LOW)                   kick: a little more on beat 1
e = ( -B + C + L,  B,  -B - C,  B )       for positions 1, 2, 3, 4, each kept between -3 and +3
```

**Step 4, the tracker.** S(p) is a log score for "this beat is position p". At each new beat:

```
r = gap / h                      the gap to the previous beat, in usual intervals
step = 0 if r < 0.7, 2 if r > 1.6, else 1       (an extra beat does not move the count; a missed one moves it by 2)
S(p) <- ln( 0.99 e^{S(p - step)} + (0.01/3) sum_q e^{S(q)} )     the count moves on; 1% chance it jumped anywhere
S(p) <- S(p) - max S + e(p)                                      add this beat's evidence
S(p) <- max( S(p), max S - 12 )                                  no position falls more than 12 under the best
```

The 1% is how readily the tracker gives up its count: lower keeps a good count longer, higher re-finds it faster
after a slip; 0.5% to 2% score within 1 point.

**Step 5, looking ahead.** The audio of the next 5 s has already arrived. The flywheel's interval predicts the next
beats at a + k h, for k = 1 .. K with K = floor((300 - 2h) / h) (the last needs one interval after it). Each adds half
its evidence, read at the position it would have:

```
A(p) = sum over k of 0.5 e_k( p + k )            (positions counted modulo 4)
bar_position = 1 + argmax over p of ( S(p) + A(p) )
```

**Step 6, timing.** Production's beats come about 20 ms before the truth's, but some come late. The position is
switched 3 ticks (50 ms) before the flywheel's beat: the beat is counted when the flywheel phase is within 3 ticks of
its next wrap, at the tick it will play.

**The truth it is compared with.** `beats[].bar_pos` of the truth files: the downbeat trackers Beat This and BeatNet,
graded only on beats where they agree (level M2). Grade: at the frame of each main truth beat outside no-beat
stretches, the slot must equal the truth's number. Where they differ: the truth knows the whole song and re-counts
freely (it jumps 8 times in Message In A Bottle), our count only knows 5 s ahead.

## One moment, worked through

Sweet Child O' Mine, open song, offline replay of the same rule (`tune_bar.py`, `moment('01', 60.0, 5)`). Usual
interval h = 28 ticks (128.6 BPM). Scores S listed for positions 1, 2, 3, 4.

| Our beat | Truth beat (position) | z(MID) | z(HIGH) | z(LOW) | z(CHG) | evidence e | S after | Given |
|---|---|---|---|---|---|---|---|---|
| 60.02 s | 60.04 s (2) | -1.43 | -0.55 | -0.31 | -0.89 | +1.25 -1.70 +2.06 -1.70 | -3.86 **-1.70** -3.01 -2.38 | 2 |
| 60.50 s | 60.50 s (3) | +0.32 | +0.85 | +0.40 | +0.96 | -0.24 +0.75 -1.13 +0.75 | -0.91 -1.36 -1.13 **-0.54** | 3 |
| 60.97 s | 60.99 s (4) | +0.92 | +0.87 | +0.57 | -0.73 | -1.48 +1.36 -1.07 +1.36 | -1.48 **+1.00** -1.87 +0.78 | 4 |
| 61.45 s | 61.47 s (1) | +0.76 | -0.15 | +0.65 | +2.28 | +0.42 +0.69 -1.60 +0.69 | **+0.20** -1.73 -1.60 -2.08 | 1 |
| 61.92 s | 61.95 s (2) | +0.71 | +0.77 | +0.51 | -1.24 | -1.44 +1.10 -0.60 +1.10 | -3.68 **+1.10** -2.50 -0.68 | 2 |

Read the first row: that beat is quiet in the snare region (z(MID) = -1.43), so on its own it looks like a 1 or a 3
(e = +1.25 and +2.06): it is wrong evidence, the truth says 2. The tracker still gives 2, because the count carried
from the beats before outweighs it. Row 2 and 3: the best of S alone points elsewhere (4, then 2), and the look-ahead
over the next nine beats turns the answer to 3 and 4. Row 4: the spectrum changes strongly (z(CHG) = +2.28, a new
chord), and C = 0.4 x 2.28 = 0.91 makes this beat a "1": with B = 0.76 + 0.5 x (-0.15) = 0.69 and L = 0.3 x 0.65 = 0.20,
e(1) = -0.69 + 0.91 + 0.20 = +0.42, against e(3) = -0.69 - 0.91 = -1.60.

## What was tried

Scores are the share of checked truth beats with the right number, mean of the 10 open songs, offline replay
(`tune_bar.py`) unless marked "grade" or "check".

| Variant | Score | Kept? |
|---|---|---|
| Fixed count from the start, best of the 4 phases chosen per song afterwards (not live, a ceiling) | 50.0 | no: it cannot re-find the 1 |
| Best phase chosen per 16 beats afterwards (not live, a ceiling of re-counting on our beats) | 78.6 | the target |
| Tracker, first settings (1% -> 5% jump, chord 0.7, look-ahead 1.0, no early switch) | 43.7 | start |
| ... without the chord change | 34.0 | no: the chord places the 1 |
| ... without the look-ahead | 42.3 | look-ahead kept |
| ... jump 1% instead of 5% | 45.7 | kept |
| ... switch 2 to 4 ticks before the beat | 47.4 to 47.5 | kept (3) |
| ... kick weight 0 or 0.6, high-band weight 0 or 1, running stats over 32 or 128 beats, cap 6 or 30 | within 1 point | flat |
| Combined: jump 1%, chord 0.4, look-ahead 0.5, early 3 (12 combinations, 49.0 to 50.1) | 50.0 | kept |
| ... running statistics from the beats already played only (as live code can) | 50.8 | **final rule** |
| ... without the extra and missed-beat steps | 49.4 | no (Another One Bites The Dust 98 -> 86) |
| Learned template on the 32 bands, each song left out in turn (weights 0.1 to 0.4) | 42.0 to 43.2 | no |
| Same final rule on the truth's own beats (not live, how much our beats cost) | 69.2 | — |
| Double-speed detection: the snare every 4 of our beats instead of every 2 | not separable (only Sucker for Pain shows it) | no |
| **Candidate, grade 1 and grade 2 (same score; grade 2 only made the per-tick storage cheaper)** | **49.8** (grade) | |
| **Candidate on the check songs** | **65.9** (check) | |

Fitted constants: the weights 1, 0.5, 0.4, 0.3, the jump 1%, the look-ahead weight 0.5 and the early switch of 3
ticks, all by hand on the open songs; the score is flat within about a point around each. The gap limits 0.7 and 1.6
were set by hand, not fitted.

## What is still open

- **Double-speed beats.** Where production counts two beats per real beat, a count of 4 of our beats is half a bar.
  The tempo judge (M08) halves the reported tempo there, but also on the truly fast Piece of My Heart and on half of
  Plastic People, so it cannot be used as the switch. Next idea: count in 8 of our beats (each position held over 2)
  when the snare comes every 4 of our beats, measured as the correlation of the snare rise between beats 2 and 4
  apart; it separated only Sucker for Pain here (lag 2: -0.26, lag 4: +0.23 in the snare band).
- **Piece of My Heart (16)**: the snare rises on the truth's 1 and 3. Either the band plays the backbeat there, or
  both trackers counted half a bar off on this live 1968 recording. Not checked by ear.
- **`beats_per_bar`**: nothing in the 20 truth songs can test it. A song in 3/4 or 6/8 would be needed.
- **Changed after the check**: `reset()` now also empties the candidate's own count and rings (a promotion needs it).
  It changes no graded number: the scoreboard builds a new listener for every song. The code as graded is
  `candidate_as_graded.py` in this folder.
- **Raspberry Pi cost**: not measured. On this PC the listener step read +45% in grade 1, then -45% in grade 2 after
  the storage was vectorized: at this scale the PC timing is noise. The per-tick work is three small sums, one log of
  22 values and one copy of 22 values; the per-beat work (about 2 a second) reads about 10 beats' features.
