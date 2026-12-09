# Findings of run `2026-12-09_subbeat_comb`: `bpm` (2026-12-09)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **The idea works where it was meant to, and the tempo still fails the check.** A comb that counts hits on the "and"
   (half-beats) *for* a tempo instead of *against* it, used as the reported tempo: `bpm` 77.2 -> 85.6 on the open songs,
   but 89.8 -> 70.5 on the check songs. Dropped.
2. **Why the check fell: the reported tempo lost production's halving.** Production reports half of a fast tempo when
   half fits nearly as well (M08), which saves the doubled slow songs. Reported raw, the new tempo kept them fast:
   Hotel California 72 -> 23, Where Is My Mind 70 -> 31 (check), Come Together 60 -> 51, Sucker for Pain 86 -> 79
   (open). The same raw report is what fixed the truly fast songs on the open side (Message In A Bottle 86 -> 100,
   Piece of My Heart 21 -> 51). The open set held two truly fast songs and two doubled slow ones; the check set holds
   two doubled slow ones and no truly fast one, so the trade went the other way. Letting the octave judge halve the new
   tempo too gave 82.9 on the open songs (grade 3), less than raw.
3. **Nightcall fell from 100 to 0.3 (check).** Its tempo was right in production all along and is wrong almost all the
   time with the new comb. Not explained: the check songs are not looked at in detail (the rule of the lab), so this
   run does not say whether it is read at half, at double or at another tempo.
4. **Plastic People's tempo is fixed: 45 -> 99.6 (open), and its beats with it (found 95.0% -> 97.4%).** Production's
   tempo there is wrong but not by an octave. The new comb finds the right one, and the planner takes it (brought to
   production's octave) once it has disagreed for most of 8 s. This part is safe for the beats on every graded song.
5. **Beats were never lost.** With the final rule, beats found 91.9% -> 92.0% on the open songs (F1 92.9 -> 93.0), and
   the gate passed on the check songs. Planning the beats at the new slow tempo directly (grade 1) was a disaster:
   Sucker for Pain found 98% -> 45% of its beats, because at the slow period the planner picks the 808 hits between
   the beats. Planning at production's fast speed and letting M20 pick the half keeps every beat.
6. **Quarter-beat teeth (sixteenths) fall into the slow trap the owner predicted.** Adding them (weight 0.25):
   `bpm` 77.9 on the open songs, Sucker for Pain 86 -> 33 and Come Together 60 -> 31 on tempo.

## The mathematics

**The onset window.** Every sweep (every 0.2 s, or on a strong hit), the analyzer takes the last 300 values (5 s at
60 a second) of its onset curve y (how much the 32 bands rose), fades the older end (weight e^(-1.5(1 - m/299)) at
position m), removes the mean and scales it to length 1. Call it ŷ.

**A comb.** For a candidate tempo x (beats per minute) the beat lasts τ = 3600 / x ticks. For every phase offset p
(where the beats start), the comb c_p is a row of 300 numbers, one per position m, built from the position within
the beat φ = ((m - 299 + p) mod τ) / τ (0 on the beat, 1/2 on the "and"):

```
production:  c(φ) = 1 - d/0.10   within 0.10 of the beat (d = distance from φ to the beat, in beats)
             c(φ) = -1           everywhere else
candidate:   c(φ) = 1 - d/0.10            within 0.10 of the beat
             c(φ) = H · (1 - d'/0.10)     within 0.10 of the "and" (d' = distance to φ = 1/2), H = 0.5
             c(φ) = -1                    everywhere else
```

Each row is then centred and scaled to length 1. The match of tempo x is the best over phases:

```
p(x) = max over p of  c_p · ŷ        (a correlation, between -1 and 1)
```

A hit on the "and" of tempo x lands where production's comb says -1: it lowers p(x). The same hit lands on a beat
of tempo 2x: it raises p(2x). With H = 0.5 it raises p(x) by half as much as a hit on the beat.

**The choice.** As in production: a scout tries 100 tempo classes (60 to 120 BPM folded by octaves, each weighed by
the preference w(x) = 0.5 + 0.5·exp(-((x - 125)/40)² / 2) for a tempo near 125 BPM), then a judge compares x/2, x
and 2x by p·w (divided by 1.2 for a jump of an octave while locked). The winner B_m is kept when its p is at least
0.15. This runs right after production's own sweep, on the same ŷ, with its own memory: production's tempo B is
not changed.

**What uses it.**
- The reported tempo (`bpm` slot): B_m, raw.
- The beat planner's period: production's B, unless B_m has not been within 6% of an octave of B over most of the
  last 8 s. Then B_m brought to B's octave:

```
off(t)   = 1 if |log2(B/B_m) - round(log2(B/B_m))| > 0.08, else 0      (0.08 octave = about 6%)
D       <- D + (off - D) / 480                                         (each tick; 480 ticks = 8 s of memory)
period   = B                                  while D <= 0.5 or off = 0
period   = B_m · 2^round(log2(B / B_m))       otherwise
```

**The truth** is the tempo of the truth's beats where two trackers agree, graded per second within 4%; an octave
off is wrong (`research/scoreboard/README.md`).

## One moment, worked through

A made-up 5 s window (script `worked.py`): a slow song at 84 BPM, a hit of strength 1 on each beat and a hit of
strength h on each "and".

| eighths h | production p(84) | p(168) | chosen | candidate p(84) | p(168) | chosen |
|---|---|---|---|---|---|---|
| 0 (none) | 0.38 | 0.34 | 84 | 0.29 | 0.25 | 84 |
| 0.6 | 0.28 | 0.49 | **168** | 0.35 | 0.36 | 168, nearly a tie |
| 1.0 | 0.24 | 0.50 | **168** | 0.34 | 0.37 | 168, nearly a tie |

With production's comb, eighths at 0.6 take p(84) from 0.38 down to 0.28 and lift p(168) to 0.49: the slow tempo
loses by far. With the new comb the eighths now *raise* p(84) (0.29 -> 0.35), as the owner wanted, but 168 still
fits about as well, and the 125 BPM preference (0.79 at 84, 0.78 at 168) does not separate them. The decision
becomes a near tie, so small differences between songs swing it either way. That is the measured behaviour on the
real songs: Sucker for Pain read at 84 for most of the song (it was 168 in production), Come Together and two check
songs at the fast tempo.

Real moment (open, `probe.py 11 8`): Sucker for Pain at 16 s, truth 84.1 BPM. Production's tempo 167.4 (the octave
judge reports half: 83.7). The candidate's B_m 83.7. The planner kept 167.4 (an octave of 83.7, so no disagreement)
and M20 played every other beat: the beats are the same as production's.

## What was tried

All numbers are grades on the open songs (`cycle grade`, script `summarize.py`, record in `variants.txt`), except the
last row (the check).

| Variant | bpm | beats found | beat F1 | Kept? |
|---|---|---|---|---|
| Production | 77.2 | 91.9 | 92.9 | - |
| 1. New comb replaces production's everywhere, H = 0.5 | 83.6 | 87.0 | 86.9 | no: gate failed, Sucker for Pain's beats 98 -> 45 (planned at the slow period, on the 808 off-beats) |
| 2. Second tempo B_m: reported raw, planner uses B_m folded to B's octave at once, H = 0.5 | 85.5 | 91.9 | 92.8 | no: short tempo flips moved Sucker for Pain's beats (98 -> 95) |
| 3. As 2, planner switches only after 8 s of disagreement; octave judge halves B_m | 82.9 | 92.0 | 93.0 | no: halving undoes the fast songs' gain |
| 4. As 3, reported raw, H = 0.7 | 85.8 | 91.8 | 92.8 | no: Sucker for Pain's beats 95 |
| 5. As 3, reported raw, H = 0.3 | 84.7 | 92.0 | 93.0 | no: flat around 0.5 |
| 6. As 3, reported raw, H = 0.5, quarter teeth 0.25 | 77.9 | 91.9 | 92.8 | no: slow trap (Sucker for Pain and Come Together near 32) |
| **7. As 3, reported raw, H = 0.5 (graded)** | **85.6** | **92.0** | **93.0** | checked |
| Check songs, variant 7 | **70.5** (production 89.8) | gate passed | gate passed | **dropped** |

Fitted: H (flat between 0.3 and 0.7: 84.7 to 85.8), the raw report (chosen on the open songs, and that choice is what
failed the check). Chosen, not fitted: 8 s, 6%, half of the memory.

## What is still open

- **The decision between a tempo and its double is still a near tie** (worked moment). The comb change makes sub-beats
  help, but nothing in the onset window alone says which level is "the beat". Something else must break the tie: the
  bass changing once per slow beat (M21: 82.8 against 77.3 in an offline replay), or the snare on 2 and 4.
- **Nightcall 100 -> 0.3 is unexplained** and should be understood before any comb change is tried again; that needs a
  new run whose plan says so (it is a check song here).
- **A smaller idea that the run supports:** keep production's tempo and its halving, and use the new comb only to
  correct a tempo that is not an octave of production's, for the planner and for the reported tempo (finding 4:
  Plastic People 45 -> 99.6 on tempo, beats found 95.0% -> 97.4%). It must be graded and checked as its own run.
- Cost: the second search adds up to one more scout (100 correlations) per sweep, about as much as production's own
  tempo search; not measured on the Pi.
