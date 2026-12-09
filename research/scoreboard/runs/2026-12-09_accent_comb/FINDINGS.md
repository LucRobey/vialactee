# Findings of run `2026-12-09_accent_comb`: `bpm` (2026-12-09)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **The accent profile of the music, measured** (open songs, mean onset at each 1/16 of the truth's beats, beat = 1):
   on the beat 1.00, the "and" 0.47, the sixteenths 0.10 and 0.15, elsewhere about 0.07 (`profile.py`,
   `profile.json`). Over the bar, beat 1 is only about 25% stronger than beats 2, 3 and 4 (0.76 to 0.82).
2. **A comb with that shape, used everywhere, makes the same trade as M23.** Offline replay (`replay.py`): tempo right
   79.4% of the time against 75.5% for production's comb, but by gaining the truly fast songs (Message In A Bottle,
   Piece of My Heart) and losing the doubled slow ones (Come Together 55 -> 48, Sucker for Pain 75 -> 60). That is
   the trade that failed M23's check. The bar-long comb does the same (79.0): a downbeat only 25% stronger does not
   break the tie between a tempo and its double.
3. **The accents cannot tell a doubled slow song from a truly fast one.** The "and" is 0.48 of the beat in Come Together
   (doubled slow) and 0.27 in the two truly fast songs, but 0.59 and 0.80 in two songs that are never doubled
   (Sweet Child O' Mine, You Know I'm No Good). In Sucker for Pain the truth's beats fall on the weaker hits ("and"
   1.66 times the beat). No threshold on this separates the two kinds of song.
4. **What does work is a correction of tempos that are wrong but not by an octave.** A second search, without memory,
   every 0.5 s, allowed to overrule production only when it disagrees by more than an octave for most of 8 s:
   offline 74.2 -> 78.7 with production's own comb and 79.4 with the accent comb. Graded: 77.2 -> 82.8 on the open
   songs, every song within 1 point except Plastic People 45 -> 99 and Genesis 84 -> 87; beats found 91.9% -> 92.2%.
   The gain is the correction more than the shape: the accent comb adds 0.7 over production's comb offline.
5. **It did not hold on the check songs: 89.8 -> 88.6.** Bohemian Rhapsody 62 -> 53 and Hotel California 72 -> 69;
   Nightcall stayed at 100 (it fell to 0.3 in M23). The check songs hold no song stuck on a wrong tempo like Plastic
   People, so the correction could only cost there. Bohemian Rhapsody changes tempo and feel many times: a second
   opinion that is right more often on average still overrules a right tempo there. Dropped.

## The mathematics

**The profile.** For each open song, the onset curve y (what production's comb reads: kick, snare and squelched mid
rises minus a hi-hat penalty, one value per 1/60 s) is divided by its mean at the truth's beats. For every truth beat
i from t_i to t_(i+1), it is read at the 16 positions t_i + j/16·(t_(i+1) - t_i), j = 0..15 (linear interpolation,
shifted by the lag of 0 or -1 tick that makes the beat largest). The mean over beats, divided by its value at j = 0,
is the song's profile; the mean over the 10 songs is P(j):

```
P = 1.00 0.30 0.08 0.07 0.10 0.09 0.07 0.13 | 0.47 0.18 0.08 0.08 0.15 0.11 0.08 0.25
    beat                    (sixteenth)       "and"              (sixteenth)
```

The values next to the beat (0.30 after, 0.25 before) are the width of a hit, not separate notes.

**The comb.** For tempo x the beat lasts τ = 3600/x ticks. For phase offset p and window position m (0..299), the
position within the beat is φ = ((m - 299 + p) mod τ)/τ, and the comb value is P read at 16·φ by linear interpolation
(circular). Each row is centred and scaled to length 1. The match is the best over phases, with ŷ production's faded,
centred, unit-length 5 s onset window:

```
p(x) = max over p of  c_p · ŷ
```

**The search** (every 30 ticks, no memory): a scout over production's 100 tempo classes, each scored p(x)·w(x) with
w(x) = 0.5 + 0.5·exp(-((x - 125)/40)²/2) (the preference for a tempo near 125 BPM), then the best of x/2, x and 2x by
the same product. Its result is C.

**The correction.**

```
off = 1   if | log2(B/C) - round(log2(B/C)) | > 0.08      (C is not within about 6% of an octave of production's B)
D  <- D + (off - D)/16                                     (each search; 16 searches = 8 s of memory)
fix = off and D > 0.5
reported tempo  = C                              while fix, else production's (with its halving, M08)
planner period  = C · 2^round(log2(B/C))         while fix, else B
```

The truth: the tempo of the truth's checked beats, read at each beat; right within 4%, an octave off is wrong.

## One moment, worked through

Plastic People at 100 s (open, recording `record.py`, numbers from `replay.py`). Truth about 122.4 BPM. Production's
tempo B = 163.9 (about 4 to 3 against the truth: not an octave), reported as is.

| | p(122.5) | p(163.9) | preference w | p·w at 122.5 | p·w at 163.9 | chosen |
|---|---|---|---|---|---|---|
| production's comb | 0.194 | 0.538 | 1.00 / 0.81 | 0.194 | 0.436 | 163.9 |
| accent comb | 0.476 | 0.569 | 1.00 / 0.81 | 0.475 | 0.461 | **122.5** |

Production's comb punishes everything between its teeth: at 122.5 most of this song's hits fall off the beat and
score -1, so p drops to 0.19. The accent comb counts them at their measured weight (the "and" 0.47, the sixteenths),
so 122.5 keeps 0.48 and, with the preference, wins. log2(163.9/122.5) = 0.42 is far from an octave, so off = 1; after
more than half of the next 8 s the correction holds and the reported tempo becomes 122.5.

## What was tried

| Variant | Tempo right, open songs | Source | Kept? |
|---|---|---|---|
| Production | 74.2 (recorded) / 77.2 (grade) | `replay.py`, grade | - |
| Production's comb, stateless, + halving | 75.5 | replay | reference of the replay |
| Beat accent comb everywhere | 79.4 (no halving), 76.2 (+ halving) | replay | no: trades doubled slow songs for fast ones |
| Beat accent comb, squared (sharper) | 77.7 / 75.5 | replay | no |
| Bar accent comb (4 beats) | 79.0 / 76.0 | replay | no: no better, 4 times the cost |
| Bar accent comb, squared | 76.2 / 73.4 | replay | no |
| Correction only, folded to production's octave | 74.1 to 74.5 | replay | no: a 4:3 error folds to the wrong octave |
| Correction only, comb's own octave: production's comb / M23 comb / beat accent / bar accent | 78.7 / 78.2 / 79.4 / 79.2 | replay | beat accent kept |
| **Correction only, beat accent comb (graded)** | **82.8** (open) | grade | checked |
| Same, check songs | **88.6** (production 89.8) | check | **dropped** |

Fitted on the open songs: the profile itself (measured, not tuned). Chosen, not fitted: 6%, 8 s, half, a search
every 0.5 s. One grade, matching the replay (+5.6 graded against +5.2 replayed).

## What is still open

- **The tie between a tempo and its double is not in the drum accents.** Two runs (M23, M26) show it: a comb sees
  strong-soft alternation, but songs of both kinds alternate alike. The next clue must come from elsewhere: the bass
  changing once per slow beat (M21, offline 82.8 against 77.3), or the chords.
- **The correction of stuck tempos is real but must not fire on songs that change tempo.** Plastic People (stuck at
  4:3 for minutes) gains 54 points; Bohemian Rhapsody loses 9. Untested guesses for a next run, to be chosen on open
  songs only: correct only while production's own match at B is low (it is unsure), or require the disagreement over
  much longer than 8 s (a stuck tempo lasts minutes).
- Cost: one extra search every 0.5 s (100 correlations), about a tenth of production's tempo search rate; not measured
  on the Pi.
