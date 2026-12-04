# Findings of run `2026-12-04_octave_backbeat`: `bpm` (2026-12-04)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **"Halve a fast tempo when half of it fits nearly as well" gets the tempo right much more often.** On the ten
   tracks nobody tuned on, the tempo is right 89.8% of the time against 77.9% for production. On the ten tracks I
   tuned on, 77.4% against 71.3%. The gate passed on both sets: no other signal moved. (Grade 3 and the check.)
2. **It is a trade, not a pure fix, on the tuning tracks.** Sucker for Pain goes from 0 to 86 and Come Together
   from 24 to 60, but Piece of My Heart (really 162 BPM) falls from 68 to 21 and Message In A Bottle (151 BPM) from
   100 to 86. Those two really are fast. To the judge they look like the doubled slow songs: half their tempo fits
   just as well (ratio 0.65 on Piece of My Heart, 0.59 and 0.68 on Come Together and Sucker for Pain).
3. **Nothing I measured from the drum streams tells a doubled slow song from a really fast one.** On the open
   tracks I tried three things at production's tempo: how much weaker every other beat is (Come Together 0.75,
   Sucker for Pain 0.70, Piece of My Heart 0.64), where the snare falls against the kick (no pattern), and the
   judge's own score at half tempo. Only the last one separates the songs a little (offline replay 76.9 against
   71.2; the other two reach 74 at best).
4. **Dropping every other beat to match the half tempo failed the gate.** `beat` fell from 76.4 to 72.1 (grades 1
   and 2). On Sucker for Pain the truth's beats fall where the onsets are weaker. The kick is stronger halfway
   between two truth beats (3209) than on them (1984), so a rule that keeps the louder half picks the wrong half
   and finds only 23 to 26% of the beats. On the other three songs I measured, the truth's beats carry the louder
   onsets (Come Together 2265 against 1303). I cannot tell whether Sucker for Pain is syncopated or its truth is
   half a beat off. That question went to the owner.
5. **So the version proposed changes only the reported tempo.** While halved, the beats still come at production's
   rate: on Come Together the lights would flash at 168 while `bpm` says 84, which is musical (eighth notes) but
   no longer the same number.

## The mathematics

Production's tempo judge looks at the onset stream of the last 5 s of arriving audio. For a candidate tempo x it
builds a pulse train (a triangle at every beat, -1 elsewhere) and measures how well it lines up with the onsets:

    p(x) = max over phases φ of  < T_x,φ , y >  /  ‖y‖

- `y`: the onset stream of the 5 s window (300 ticks at 60 a second), faded towards the past (the oldest tick
  weighs e^-1.5 ≈ 0.22) and with its mean removed;
- `T_x,φ`: the pulse train at tempo x and phase φ, scaled to mean 0 and length 1;
- `p(x)`: a correlation between -1 and 1. 1 means the onsets fall exactly on the beats of x, 0 means no relation.

Production picks B among half, once and twice the tempo found by its scout, maximising p(x) times a soft
preference for tempos near 125 BPM. The candidate leaves all of this unchanged and adds one decision after each
sweep (a sweep runs at each strong onset, or at least every few frames):

    half  =  (B ≥ 140)  and  (p(B/2) > 0.55 · p(B))
    bpm   =  B / 2  if half,  else  B

- `B`: production's tempo, in beats per minute;
- `140`: only a fast tempo may be halved. Below it, half would be under 70 BPM, where songs are rare;
- `0.55`: "nearly as well". A pulse train at B/2 always matches half of the beats of a song at B, so p(B/2) is
  about half of p(B) on a song that is really at B. Above 0.55, the slow pulses fit better than that.

The decision is kept until the next sweep with enough sound (an onset level of at least 1). It is made on the
arriving audio, like production's own tempo, and reaches `bpm` without delay, also like production's tempo. The
beats (`is_beat`, the flywheel and its phase) are not touched.

The truth it is compared with is the tempo of two beat trackers that agree (level M2), read at each truth beat. The
score is the share of those beats where the reported tempo is within 4% of the truth. Half and double count as
wrong.

## One moment, worked through

Sucker for Pain, audio arriving at 120 s (speaker time 115 s). Truth tempo 84.5 BPM.

    B       = 168.5 BPM  (production's tempo, rounded to the 169 BPM pulse train)
    p(B)    = 0.489
    p(B/2)  = 0.383      (84 BPM pulse train)
    0.55 · p(B) = 0.269  <  0.383   and   B ≥ 140   ->  half
    bpm     = 168.5 / 2 = 84.3 BPM   (truth 84.5: within 4%, right)

The same song at 90 s: B = 167.4, p(B) = 0.568, p(B/2) = 0.300, ratio 0.53, so it is not halved and stays wrong.
The song sits close to the threshold, which is why it scores 86 and not 100.

Piece of My Heart at 60 s: B = 163.9, p(B) = 0.500, p(B/2) = 0.326, ratio 0.65, so it is halved and becomes wrong
(truth 162).

## What was tried

| Variant | Formula that changes | Score `bpm` | Kept? | Source |
|---|---|---|---|---|
| production | - | 71.2 open | - | offline replay (`tune_octave.py replay`), matches the grade's 71.3 |
| A. every other beat weak | half if alternation of the drum stream at B < 0.6 / 0.7 / 0.8 (B ≥ 140) | 73.3 / 74.1 / 72.8 open | dropped: separates nothing | offline replay |
| A'. same on the whole onset stream | as A | 73.1 / 73.8 / 72.8 open | dropped | offline replay |
| backbeat | cosine of the kick-to-snare angle on a two-beat cycle | not replayed: no track pattern | dropped | `tune_octave.py look` |
| B. judge ratio | half if p(B/2) > r · p(B), B ≥ floor | r 0.55: 76.9 (floor 140), 78.2 (floor 155); r 0.6: 76.8 / 77.0; r 0.65: 76.1; r 0.7: 75.7; r 0.5: 75.5; r 0.45: 73.0 | **kept**, r 0.55 and floor 140 (the floor of 155 is a fit to these tracks) | offline replay |
| C. a stronger slow preference | half if B > 140 / 155 / 165 | 70.8 / 80.5 / 83.4 open | dropped: 165 only works because Piece of My Heart sits at 161 and Come Together at 166 | offline replay |
| grade 1: B, beats halved too (louder onset parity kept) | drop every other beat while halved | bpm 77.3, beat 76.4 -> 72.1 | gate failed | grade 1 |
| grade 2: same, kick parity | parity chosen on the kick stream | bpm 77.3, beat 72.1 | gate failed | grade 2 |
| **grade 3: B, tempo only** | beats untouched | **bpm 77.4 open, 89.8 check** (production 71.3 / 77.9), gate passed | **proposed** | grade 3 and check |

Fitted constants: the ratio 0.55 (the score is flat between 0.55 and 0.6, within 0.1 point, and falls by 1.4 points
at 0.5) and the floor 140 (chosen as "fast", not fitted; 155 replays 1.3 points higher on the open tracks).

## What is still open

- Piece of My Heart and Message In A Bottle lose. Something beyond the onsets is needed to tell a fast song from a
  doubled slow one. A guess, not tested: the bass notes. In a slow song the bass changes note at most once per
  slow beat, and in a fast rock song it often changes on each fast beat. That would add a third condition to
  `half`, the rate of change of the lowest bands' pitch.
- Plastic People (45) is at 4:3 of its tempo, not double. This rule does not touch it.
- When halved, `beat` and `bpm` disagree by a factor of two. A beat parity rule that agrees with the truth needs the
  question on Sucker for Pain answered first (finding 4).
- Where Is My Mind and Hotel California (check tracks) are the other doubled songs. I did not look at what the rule
  did there (check detail is not read). The check number says the set gained 12 points overall.
