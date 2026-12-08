# Findings of run `2026-12-08_no_beat_pulse`: `no_beat` (2026-12-08)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **The open-song gain does not carry over to the check songs.** On the 8 graded open songs `no_beat` goes from 86.1 to
   93.3. On the 6 graded check songs it goes from 88.2 to 88.3. Song by song on the check set: Nobody Rules the Streets
   81.9 -> 90.1, Bohemian Rhapsody 73.6 -> 67.2, the four others within 1 point. Over all 14 graded songs the mean goes
   from 87.0 to 91.2, but most of that comes from two open songs I tuned on.
2. **The rule is now tested on new music, and it does not move much there.** The one constant fitted on the open songs is the threshold 0.08. The new measure helps where a drumless passage has held low notes (piano, pad, bass)
   and the tempo judge stays sure of itself: Sucker for Pain's intro (51.7 -> 90.9) and Plastic People's breaks (80.5 -> 97.3).
   The six check songs seem to hold few such passages.
3. **The share of the low end that is attack is the best "no drums" measure found so far.** Over ±2 s, the rise of
   the three lowest bands divided by their level ranks "no beat" moments under "beat" moments on every graded open
   song. On a scale where 0 is perfect separation and 0.5 is chance, it scores 0.01 to 0.38 per song (mean 0.11).
   The tempo judge's confidence, which production uses, scores 0.01 to 0.85 (Sucker for Pain 0.85: the judge is
   *more* sure in the drumless intro than with the drums). Measured with `tune_no_beat_pulse.py` (capture, then the
   feature tables written from it).
4. **On its own, the measure is not enough.** Used alone (no kick condition), the best threshold gives 90.3 on
   the open songs, with Another One Bites the Dust 94 -> 65 and "no beat" on 54% of Come Together. Inside one song the two sides can be close: Sucker for Pain reads 0.074 in its intro and 0.081 with the drums. What keeps it right is the kick
   condition production already has (no kick for 2 s). The new measure only decides *between* moments without kicks,
   as a second reason next to the unsure judge.
5. **It does not depend on the input level.** Played at half and at double level, three open songs give exactly the
   same `no_beat` (0.0% of the time different; `side_checks.py volume`).
6. **What it costs on the songs nobody grades.** On Come Together, which has no no-beat stretch, "no beat" goes from 0.7% to 9.0% of
   the song (145 s to 153 s, 210 s to 218 s, 250 s to 260 s). Inside the beat parts of the graded open songs it rises
   on Sucker for Pain (10.0% -> 17.4%) and Piece of My Heart (8.5% -> 11.5%), and stays the same elsewhere
   (`side_checks.py false`).

## The mathematics

Everything is measured when the audio arrives, 5 s before the speakers play it. The decision is made for the
instant `T = now - 2.5 s`, the middle of the look-ahead, as production already does.

**Step 1, the rise and the level of the low end, each tick.** `E_b` is the level of band `b` of the audio front
end (the 32 bands; b = 0, 1, 2 are the three lowest, about 20 Hz to 130 Hz). The rise is how much a band went up
since the tick before, counted only when it goes up:

```
level(t) = E_0(t) + E_1(t) + E_2(t)
rise(t)  = max(0, E_0(t) - E_0(t-1)) + max(0, E_1(t) - E_1(t-1)) + max(0, E_2(t) - E_2(t-1))
```

**Step 2, the attack share around the instant.** Both are averaged from 1 s before to 1 s after `T` (121 ticks at 60
a second; the window ends 1.5 s before the newest audio, so it is known):

```
a(T) = mean of rise over [T - 1 s, T + 1 s]  /  mean of level over [T - 1 s, T + 1 s]
```

`a` has no unit. A kick drum makes the low bands jump and fall back, so they rise a lot for the level they hold
(`a` = 0.081 and 0.089 at the two drum moments worked through below). A held bass, piano or pad note holds the
level and rises little (`a` = 0.074 and 0.045 at the two no-beat moments below). Both parts grow together with the volume, so `a` does not
change when the music is louder or softer.

**Step 3, the raw answer for the instant** (production's rule, with one more reason added):

```
gap(T)  = (time of the first kick after T) - (time of the last kick before T)      [s]
raw(T)  = 1  if  gap(T) > 2 s  AND  ( c(T) < 0.45  OR  a(T) < 0.08 )
          0  otherwise
```

`c` is the tempo judge's confidence (0 to 1) about the 5 s that have just arrived, whose middle is `T`. The kicks are
production's confirmed kicks. 2 s and 0.45 are production's own settings, unchanged; 0.08 is the only new constant
(about the point under which the low end is more "held notes" than "hits").

**Step 4, the slot.** As in production: `no_beat` at speaker time is the majority of the raw answers of the last 5 s
(more than half of them say 1), written once the speakers have reached the music.

**The truth** is the owner's stretches (`regions.no_beat`), checked by ear on all 20 songs. The grade is the mean of
"right while the truth says no beat" and "right while it says beat", only on songs that have a no-beat stretch.

## One moment, worked through

Sucker for Pain, 10 s into the song (the drumless intro; the truth says no beat). Numbers from the capture of the open
tracks:

- the last kick before 10 s and the first kick after it are 2.47 s apart: `gap = 2.47 > 2`, so the kick condition holds;
- the tempo judge is sure: `c = 0.62`, not under 0.45. Production stops here: raw = 0, "beat";
- the low end over 9 s to 11 s: mean rise 37.8, mean level 507.8, so `a = 37.8 / 507.8 = 0.074 < 0.08`;
- raw = 1, "no beat". Most raw answers of the intro read the same, so the slot says "no beat" over most of the intro.

For contrast, 30 s into the same song (drums playing, the truth says beat): mean rise 290.5, mean level 3586.3,
`a = 0.081`, just over 0.08. The kicks are 0.38 s apart anyway, so raw = 0 whatever `a` says.

Plastic People at 90 s (break, no beat): `gap = 3.6 s`, `c = 0.49` (the judge is fairly sure, so production says "beat"),
`a = 125.9 / 2826.7 = 0.045`, raw = 1. At 60 s (drums): `a = 0.089`, gap 0.48 s, raw = 0.

## What was tried

All scores are on the 8 graded open songs, from an offline replay of the rule on one capture of the open songs
(`tune_no_beat_pulse.py sweep`, `sweep2`, `fine`), except the lines marked "grade" or "check".

| Variant | Score (open) | Kept? |
|---|---|---|
| Production (kick gap > 2 s AND judge < 0.45, 5 s majority), replayed | 86.2 (grade: 86.1) | baseline |
| Attack share alone, `a < 0.08` over ±1 s, rise from the kick stream or from the plain low bands | up to 88.0 / 87.6 | dropped: "no beat" on 70% to 96% of Come Together |
| Attack share AND kick gap > 1 s or 2 s (judge dropped) | 90.2 to 90.3 | dropped: Another One Bites the Dust 94 -> 65 (its break has handclaps, the judge caught it) |
| Kick gap > 2 s AND (judge < 0.45 OR `a < T`), T from 0.06 to 0.10 | 88.5 / 91.8 / 93.4 / 92.4 | **kept, T = 0.08** |
| Same, threshold relative to the song's usual attack share (running mean, started from 0.10 as if 0, 30 or 120 s had been heard) | 88.7 / 92.2 / 93.8 | dropped: +0.4 for a second constant, and the gain comes from the starting value |
| Same rule, judge threshold 0.40 instead of production's 0.45 | 94.1 | not taken: it changes a production setting for 0.7 |
| Candidate, grade 1 (rise read from the analyzer's kick stream, weighted 2 / 1.8 / 1.2) | 88.2 (grade) | bug: the replay used the plain sum, which reads about 1.6 times lower |
| **Candidate, grade 2 (plain sum, as replayed)** | **93.3 (grade)**, check **88.3** (production 88.2) | proposed |

How flat around the chosen constant (replay, open songs): threshold 0.070 -> 90.9, 0.075 -> 93.2, 0.080 -> 93.4,
0.085 -> 93.0, 0.090 -> 92.8. The drop under 0.075 is all Sucker for Pain (92 -> 73): its intro sits around 0.07.
Attack window ±0.5 s, ±1 s or ±1.5 s: within 0.7 point.

## What is still open

- **Why Bohemian Rhapsody loses 6.4 points** on the check songs is not looked at (its track detail is shown only
  because the run is frozen, and must not tune the next idea). A guess, not tested: its piano and vocal passages
  between drum parts have no kick and little attack, so "no beat" now covers more of what the owner counts as beat.
- **The guitar intro of Sweet Child O' Mine** (16 s to 27 s, a beat for the owner) is still called "no beat" by
  production and by this candidate. This measure cannot tell a riff in time from a free intro.
- **Roadgame 113 s to 131 s and Genesis 152 s to 170 s**: production says "no beat" where there is a beat, because the
  kick finder misses kicks there. Those mistakes stay. A third condition "the low end has a lot of attack, so drums are
  playing" (`a` high cancels "no beat") could remove them. Not tried.
- The edges still come from the 5 s majority vote. A narrower vote (±1 s or ±2 s instead of ±2.5 s) gave 0.3 to 2 points less in the replay.
