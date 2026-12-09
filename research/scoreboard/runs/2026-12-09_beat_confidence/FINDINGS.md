# Findings of run `2026-12-09_beat_confidence`: `beat` (2026-12-09)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
All numbers are measured offline on the 10 open songs (`measure.py`); no candidate was built, nothing was graded or
checked, so there is no chart.

## What I found

1. **Production's beats are rarely false: 240 of 4 732 planned beats (5%)** outside the no-beat stretches (4 472 hits, 20 on unchecked truth). The larger
   loss is the beats it misses (found 93.0%, right 94.7%, F1 93.6 in this replay, which matches the scoreboard's 94).
   A confidence can only help to remove beats, so it works on the smaller half of the problem.
2. **The profile confidence separates false beats from hits no better than the test production already does.** The
   chance that a random false beat scores below a random hit (AUC, 0.5 = useless, 1 = perfect), all open songs pooled:
   production's peak test 0.75, profile match over two beats 0.73, over one beat 0.71, "is the beat in the best phase"
   0.55. Per song it ranges from 0.39 (Sucker for Pain, 6 false beats) to 0.93 (Plastic People).
3. **Dropping low-confidence beats always lowers the score.** Removing the 2% least sure beats: F1 93.6 -> 93.3 at best
   (profile over two beats), found 93.0% -> 91.8%. At 20%: F1 82.4. Each removed false beat costs several real ones.
4. **The surprise: most false beats sit on real hits.** 67% of the false beats (about 160 of 240) are at least 0.35 of a beat from the nearest
   truth beat (on the "and"), and on Come Together, the song with the most of them (83), 99% are. They come from beats
   planned at double speed, where every other beat lands on the eighth-note hit. That "and" is loud, so the false beat
   often has a *stronger* onset and a better profile match than the true beat next to it (worked moment below). The
   confidence cannot see that it is wrong, because locally it is not wrong; it is the period that is wrong (the M20 /
   M25 question, not a placement question).
5. The others are misplaced by a quarter of a beat (Genesis 68% of its 34, Plastic People 48% of its 44): beats that
   drift between hits. There the confidence is useful (AUC 0.72 and 0.93), but these are only about 45 beats on 10
   songs.
6. At a resolution of one sixteenth, the profile prefers the planned position (shift 0) for only 27% of the hits, but a
   shift within one sixteenth for 81%: the onset peak is about a sixteenth wide (the profile itself has 0.30 one sixteenth
   after the beat). The beat grid of the profile cannot place a beat more finely than the planner already does.

## The mathematics

The inputs, all on the song's clock (60 ticks a second):
- `y[k]` the onset curve the tempo comb reads (production's `odf_buffer`, one value per tick of arriving audio);
- `t_i` production's planned beats (the rising edges of the recorded `beat` slot);
- `P[j]`, j = 0..15, the measured accent profile of run `2026-12-09_accent_comb`: the mean onset at 16 positions of a
  beat, `P = 1.00 0.30 0.08 0.07 0.10 0.09 0.07 0.13 0.47 0.18 0.08 0.08 0.15 0.11 0.08 0.25`.

The local period is half the distance between the previous and the next beat:

```
T_i = (t_{i+1} - t_{i-1}) / 2
```

The onsets around beat i are read at 16 points per beat, one tick early (the lag at which the profile was measured):

```
o_j = y( 60 * (t_i + j * T_i / 16) - 1 )        j = 0..15        (one beat after the beat)
o_j = y( 60 * (t_i - T_i + j * T_i / 16) - 1 )  j = 0..31        (the beat before and the beat after)
```

The confidence is the Pearson correlation between these onsets and the profile repeated over the same span. It is 1
when the onsets rise and fall exactly as the profile does, 0 when they are unrelated:

```
c_i = sum_j (o_j - mean o)(P_j - mean P) / sqrt( sum_j (o_j - mean o)^2 * sum_j (P_j - mean P)^2 )
```

The "phase margin" reads 64 points and computes the same correlation with the window shifted by s sixteenths,
s = -8..7. The margin is `c(0) - max over s != 0 of c(s)`: positive when the beat sits where the profile fits best.

Production's own test, used as the yardstick ("peak"): the largest onset within 6 ticks (100 ms) on each side of the
beat, divided by the mean onset over the beat after it.

How a confidence is judged: each beat is labelled with the grader's own matching (`grade.match_events`, a truth beat
within 50 ms, one-to-one, checked truth only): *hit* or *false*. The AUC is the share of (hit, false) pairs where the
false beat has the lower confidence:

```
AUC = P( c_false < c_hit ),   ties count half
```

There is no truth of confidence; the truth used is the beats of `research/truth/tracks/<id>.json` (checked where two
trackers agree), and the grader's 50 ms tolerance.

## One moment, worked through

Come Together, at 87.2 s, where production runs at double speed (T = 0.367 s, 164 BPM; the song is about 82 BPM).
Onsets at 16 points of each beat, divided by their mean (`moment.txt`):

```
87.250 s  hit   (truth 11 ms away)  1.62 3.23 1.07 0.37 0.24 0.87 1.71 0.46 0.11 0.06 1.24 4.51 ...   c = 0.00  peak 3.3
87.617 s  FALSE (truth 355 ms away) 4.51 5.69 0.92 0.03 0.14 0.00 0.18 0.06 0.27 0.17 0.50 0.76 ...   c = 0.35  peak 6.9
87.983 s  hit   (truth  2 ms away)  1.35 2.22 3.79 3.77 0.33 0.70 0.04 0.01 0.32 0.08 0.02 0.56 ...   c = 0.41  peak 4.8
88.350 s  FALSE (truth 369 ms away) 2.20 4.09 3.48 0.04 0.03 0.66 0.16 0.08 0.14 0.34 0.54 0.52 ...   c = 0.18  peak 4.9
```

The false beat at 87.617 s sits on the loudest hit of the passage (4.51, then 5.69): its confidence (0.35) and its peak
(6.9) are higher than those of the true beat before it (0.00 and 3.3). Any threshold that removes it removes that true
beat first. Seen from the beat alone, nothing is wrong with it.

For comparison, a hit on a steady passage of the same song (60.65 s, at the right tempo, T = 0.733 s):
`6.42 1.12 0.04 0.20 0.06 0.16 0.02 0.26 4.12 2.02 0.11 0.18 1.12 0.07 0.09 0.03`, c = 0.94 over one beat: the profile
shape, a big beat, a clear "and" at position 8, little elsewhere.

## What was tried

All offline, on the open songs only, script `measure.py` (outputs `auc.txt`, `replay.txt`, `false.txt`, `moment.txt`).
Nothing was fitted: the profile comes from the earlier run, the thresholds are percentiles of the confidence itself.

| Confidence | AUC (pooled) | Best use: drop the least sure 2% | Kept? |
|---|---|---|---|
| production's peak test (yardstick) | 0.75 | F1 93.6 -> 92.9, found 93.0 -> 91.4% | (already in production) |
| profile over one beat | 0.71 | 93.0, found 91.3% | dropped |
| profile over two beats | 0.73 | 93.3, found 91.8% | dropped |
| phase margin (best shift at 0?) | 0.55 | 92.8, found 91.3% | dropped |

Dropping 5%, 10% or 20% is worse every time (`replay.txt`; at 20% F1 80.9 to 82.7). The plan's stop rule was an AUC
under 0.70 or a replay gain under 1 point: the AUC passes (0.73) but the replay loses, so no candidate was written.

## What is still open

- The false beats are mostly a period problem (double speed: Come Together 83 of 240). The confidence cannot fix them;
  what would is choosing the slow tempo there, which is M20 (Come Together is halved on only 80% of the song) and M21.
- The idea may still serve as a *level*, not a filter: lights flashing harder on solid beats. That needs no false-beat
  test, but it needs a contract slot and an ear to judge it; nothing here says whether it looks better.
- For `bar_position` (M28), a per-beat weight is still possible, but finding 4 says the weakest beats are not the wrong
  ones; weighting by confidence would mostly down-weight soft true beats.
- The misses (7% of truth beats) are the larger loss. A next beat idea should look at where they are (no beat
  planned near a truth beat), not at false beats.
