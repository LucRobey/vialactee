# Findings of run `2026-12-04_bar_on_planned_beats`: `bar_position` (2026-12-04)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Only numbers that were measured; an explanation that was not tested is marked as a guess.

## What I found

1. **The beats are not what holds `bar_position` back, except on the songs heard at double speed.** On the planned
   beats (promoted this morning), the best fixed count over each stretch of 16 beats would score 97 to 100 on 8 of
   the 10 open songs: the beats are in place, only the count is wrong. The two exceptions are Come Together and
   Sucker for Pain, the slow songs whose beats run at twice the true rate (half our beats fall between two true
   beats, so four of our beats are only half a bar).
2. **The evidence, not the counter, caps the score.** Feeding production's counter the truth's own beats gives 70.4;
   on our beats it gives 59.7 (offline replay of production's rule). Re-tuning the weights of the existing counter
   moves it by less than a point. So the snare / chord change / kick evidence can place the bar about 70% of the
   time at best; this run does not change it.
3. **A second count spanning 8 of our beats fixes the doubled songs, if it is shown only on them.** Each bar
   position is held over two of our beats; the evidence is put on every other beat. Shown always, it scores 34.9
   (it ruins the normal songs, which then count two bars as one) but 97 on Sucker for Pain. Choosing between the 4-
   and 8-beat count by which fits the evidence better never chooses 8 (59.7 to 60.2 for every setting tried): the
   evidence fits both equally, because the 8-count is the 4-count stretched.
4. **The tempo judge already knows which songs are doubled.** Production's tempo number (`effective_bpm`, which its
   judge halves on slow songs) is about half the rate of the planned beats on exactly those songs. Showing the
   8-beat count when that ratio is between 0.4 and 0.6 gives 67.2 offline, 65.3 live on the open songs (production
   57.7) and **71.5 on the check songs** (production 62.0). Gate passed on both.
5. **Song by song** (production -> candidate), the only songs that move:
   - open: Sucker for Pain 25.9 -> 87.1, Come Together 38.8 -> 48.7, Piece of My Heart 8.1 -> 19.1,
     **Message In A Bottle 47.6 -> 41.6** (the judge halves this fast song part of the time, wrongly);
   - check: Where Is My Mind 24.2 -> 72.6, Hotel California 22.6 -> 56.2, Bohemian Rhapsody 30.7 -> 44.1,
     Sugar 75.1 -> 74.9.
   - Nobody Rules the Streets stays at 46.5: its loss from the beat promotion is not this problem (its beats are
     not doubled) and remains open.

Surprise: the fit test (finding 3) cannot tell a bar of 4 from a bar of 8 at all, whereas the tempo judge, built for
a different job, does it well.

## The mathematics

Production's counter (`music/BarPositionSignal.py`, unchanged) keeps, at each of our beats j, a score `S[p]` for each
bar position p = 1..4: the log of how likely it is that beat j is position p.

**1. Moving on by one beat.** With `gap` the ticks since the previous beat and `ibi` the median of the last 8 gaps,
the step is 0 if `gap / ibi < 0.6` (an extra beat), 2 if `> 1.6` (a missed beat), else 1:

    S[p] <- logaddexp( S[p - step] + log(1 - eps),  log(eps / 3) + logsumexp(S) )      eps = 0.01

- The first term moves the count on; the second lets any position jump anywhere with a small chance `eps`, so a
  wrong count can recover.

**2. Evidence.** From the bands at the beat, `e[p]` adds to `S[p]`: a snare (mid/high bands above their usual level)
says 2 or 4, a chord change and a kick say 1. Scores more than `CAP` below the best are raised to `CAP` below it, so
the count never becomes too sure. The position shown is `argmax(S + look)`, with `look` the same evidence read on
the beats still to come in the 5 s look-ahead.

**3. The 8-beat count (new).** A second score `S8[s]` for s = 0..7, where state s means "position s // 2 + 1, first
(even s) or second (odd s) of its two beats". It moves exactly as in 1 with 8 states (`eps / 7` instead of
`eps / 3`), and the evidence goes on the even states only:

    e8[2p] = e[p],   e8[2p + 1] = 0

- An odd state is a beat that falls between two true beats (when our beats run at double speed): it carries no
  evidence. The position shown is `argmax(S8 + look8) // 2 + 1`.

**4. Which count is shown.** With `bpm_rep` the tempo the analyzer reports (`effective_bpm`) and `bpm_beats` the rate
of the beats played (60 / their gap):

    ratio = bpm_rep / bpm_beats;     show the 8-beat count if 0.4 < ratio < 0.6, else the 4-beat count

- On a normal song the judge reports the rate of the beats: ratio about 1. On a slow song heard at double speed it
  halves the tempo but the planner still beats at the doubled rate: ratio about 0.5. Both counts run all the time,
  so switching costs nothing.

**The truth it is compared with.** `beats.p`, the position in the bar of each checked truth beat; each truth beat is
graded by the position shown at our nearest beat, the count started 3 ticks early using the phase (production's
rule, unchanged).

## One moment, worked through

Sucker for Pain, 60.1 to 61.2 s (open song, `moment.py`). Our beats come every 21 ticks (171 BPM); the judge reports
84 BPM: ratio 0.49, so the 8-beat count is shown. `e` is the evidence on positions 1 2 3 4.

| our beat | truth | evidence e | 4-beat count shows | 8-beat count: state, shows |
|---|---|---|---|---|
| 60.10 s | between two beats | +0.58 -0.03 +0.03 -0.03 | 3 | 5, 3 |
| 60.45 s | **beat 4** | -2.37 +2.20 -2.10 +2.20 (snare) | 4 (right) | 6, **4** (right) |
| 60.80 s | between two beats | -0.00 +0.14 -0.02 +0.14 | 1 | 7, 4 |
| 61.17 s | **beat 1** | -0.08 +0.12 +0.30 +0.12 | **2 (wrong)** | 0, **1** (right) |

The 4-beat count moves on at every one of our beats, so after a beat in between it is one position ahead at the
next true beat. The 8-beat count spends two beats on each position and lands on 1 at the true downbeat.

## What was tried

All on the ten open songs. "Replay" = `tune_bar8.py` on the recording of the planned beats; "grade" = `cycle grade`.

| Variant | Score (open) | Source | Kept? |
|---|---|---|---|
| production's rule | 59.7 | replay | baseline (live grade 57.7) |
| production's counter on the truth's own beats | 70.4 | replay | shows the cap of the evidence |
| 4 and 8 side by side, the better fit shown (margin 0.5 to 8, memory 16 to 128 beats, odd-state evidence -0.5 to 0.5) | 59.2 to 60.2 | replay | no: never picks 8 |
| always 8 | 34.9 (Sucker for Pain 97) | replay | no |
| 8 when the judge ratio < 0.6 / 0.7 / 0.8 | 67.2 / 64.0 / 64.0 | replay | < 0.6 |
| ratio < 0.7 read 5 s ahead | 64.6 | replay | no |
| ratio bands with a lower bound / smoothing over the last beats | 66.8 to 67.6 | replay | no: within noise, simplest kept (0.4 to 0.6) |
| **grade: ratio 0.4 to 0.6** | **65.3** (production 57.7), gate passed | grade | yes |
| check | **71.5** (production 62.0), gate passed | check | run frozen |

Live and replay differ by 2 points, almost all on Message In A Bottle between 20 s and 120 s, where the evidence is
weak and the count is path-dependent (a guess: a single beat placed differently by the live planner sends the count
to another position for a while).

Constants: only the band 0.4 to 0.6 was chosen on the open songs; the 8-beat count reuses production's settings.
Cost on this PC: within noise (the grade measured the candidate faster than production, 0.470 against 0.696 ms,
which is machine noise; the 8-state update is a few vector operations per beat). Not measured on the Raspberry Pi.

## What is still open

- **Message In A Bottle** loses 6 points because the judge halves this fast song part of the time; a better judge
  of slow against fast (work list M14) would fix both this and the doubled songs at their source.
- **The doubled songs' beats themselves (M20):** half our beats still fall between true beats on those four songs.
  If the planner learns to beat at the slow tempo, this run's switch stops firing there and production's count
  takes over, so the two do not conflict.
- **Nobody Rules the Streets** (85 -> 47 since the beat promotion) is not explained; it is a check song and was not
  looked into.
- **The evidence caps the score at about 70** even on perfect beats: better downbeat evidence is the next big step
  for `bar_position`.
- Not verified: the Raspberry Pi cost, and what it looks like on the lights.
