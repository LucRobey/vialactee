# Findings of run `2026-12-01_kick_present_strict`: `kick_present` (2026-12-01)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

**Result: dropped.** Asking for 3 kicks in the 3 s before and 3 in the 3 s after lifts the score from 81 to 87 on
the open tracks, but on the ten check tracks it gives 89.6 against production's 89.1: half a point. It buys that by
being wrong more often while the kick is really there, and by switching about 0.6 s earlier at the edges.

## What I found

1. **Production's fault is a handful of false kicks, and they are sparse.** Where the truth says "no kick" but
   production says "kick present", our kick finder still reports about 0.6 kicks a second (Sucker for Pain intro
   0.6/s, Roadgame intro 0.7/s, Genesis intro 0.6/s). Inside real kick passages it reports 1.2 to 2.4 a second.
   One kick on each side within 2 s is enough to keep production on, so 0.6 a second keeps it on about half the
   time (Sucker for Pain: on for 52% of its 24 s intro, 67% of the break at 44 s to 58 s).
2. **Their strength does not give them away.** The false kicks have a median strength of 0.80 to 1.00 of the recent
   loud peaks, the same as real kicks (0.86 to 1.00). The reason: the "recent loud peak" falls back when the music is
   quiet (it halves in 4 s), so in a passage without drums a modest thump is already "strong". So "ignore weak kicks"
   (an idea of the work list) cannot work on this strength: it scored at best 86.9 on the open tracks, and only by
   also counting kicks.
3. **Counting kicks works on the open tracks, on a wide plateau.** About one kick a second on each side is the key:
   3 in 3 s gives 87.3, 4 in 4 s 87.4, 5 in 5 s 88.0 (offline replay; production replayed 80.6). The graded
   candidate (3 in 3 s) scored 86.9, within half a point of its replay.
4. **It does not carry to the check tracks.** 89.6 against 89.1 for production. The open tracks happen to hold the
   songs with long passages of false kicks (Sucker for Pain +15, Genesis +12, Plastic People +12, Sweet Child O'
   Mine +10); production already scores 89 on the check tracks, so there was less to win there, and what is won is
   paid for on the other side.
5. **The price: the "on" side and the edges.** On the open tracks, right while the kick is there falls from 98% to
   89%, and right while it is not rises from 63% to 85%. The median edge moves from 0.32 s early to 0.95 s early:
   the rule needs 3 kicks after the instant, so it turns off up to 3 s before the last kick, and turns on only once
   3 kicks have been played. Piece of My Heart (live, our finder catches only 1.2 kicks a second there) loses 4
   points.
6. **A better shape, found after the check (offline, open tracks only, not graded):** keep production's stretches
   whole, but only those that contain at least one instant where the strict rule holds. This keeps production's
   edges (0.32 s early) and its 97% while on, and still gives 85.6 (5 in 5 s) against 80.6. It is the next try.

Also seen: in Sucker for Pain's intro the false kicks come in pairs 0.36 s apart, every 2.8 to 3.2 s (6.55 and 6.93,
9.43 and 9.80, 12.27 and 12.63 ...). A guess, not checked by ear: a repeated low piano or bass figure. And on Message
In A Bottle the truth says "no kick" from 274.3 s to the end while its own kick list holds 27 kicks there (the
fade-out): see the question added to `research/OWNER_QUESTIONS.md`.

## The mathematics

The input is the list of kick times that production already finds (`music/BandKickSignals.py`: a kick is a peak of
the analyzer's kick stream that stands 4 times above its 1 s average, reaches half of the recent loud peaks, and
comes in good part from the lowest band). Call them t_1 < t_2 < ... in seconds, measured when the audio arrives.

The instant being decided is the one the speakers play now:

    s = now - L

where `now` is the time of the newest audio and L = 5 s is the look-ahead. Because the analyzer has already heard the
5 s after s, every kick up to s + 5 s is known.

Count the kicks on each side of s, in a window of W seconds:

    B(s) = number of kicks t_i with  s - W < t_i <= s        (kicks just played)
    A(s) = number of kicks t_i with  s < t_i <= s + W        (kicks about to be played)

and say the kick is present when both sides have enough:

    kick_present(s) = ( B(s) >= N ) and ( A(s) >= N )

with W = 3 s (how far to look on each side) and N = 3 (so on average one kick a second on each side). Production
is the same formula with W = 2 s and N = 1. In the code the counts are kept with three pointers into the list of
kicks (first kick after s - W, after s, after s + W), which only move forward: a few integer steps per tick.

Why one a second: real kick passages give 1.2 to 2.4 kicks a second in our finder, false ones about 0.6. A window
of W seconds holding N kicks asks for a rate of N / W; at 1 a second, a 3 s window of a real passage is short of 3
kicks only when the finder misses several in a row, and a 3 s window of a false passage rarely holds 3.

The truth it is compared with (`research/truth/measures.py`, `kick_regions`): the level of the kick band of the
separated drum track, compared with a reference level of the song; the stretches where that level keeps coming
back are "kick present". Level M2 when a second method (the clustered kick hits of the drum model) covers the
stretch. Where they differ: the truth uses a level, so a kick that gets quieter (fade-out) leaves the stretch; ours
counts hits, whatever their level.

The grade is the balanced score: the mean of "share of the time right while the truth says on" and "share right
while it says off", so a signal stuck on one answer gets 50.

## One moment, worked through

Sucker for Pain, at s = 11.0 s (truth: no kick, the intro runs to 24.1 s). The kicks our finder reports nearby
(measured): 6.55, 6.93, 9.43, 9.80, 12.27, 12.63, 15.15 s.

- Production (W = 2, N = 1): kicks in (9.0, 11.0] are 9.43 and 9.80, so 2 >= 1; in (11.0, 13.0] are 12.27 and
  12.63, so 2 >= 1. Present: **on**, which is wrong.
- Candidate (W = 3, N = 3): kicks in (8.0, 11.0] are 9.43 and 9.80, so B = 2 < 3. **Off**, which is right.

At s = 35.0 s (truth: kick present, 24.1 s to 44.4 s), kicks 32.62, 33.68, 34.40 | 35.47, 36.23, 36.55, 37.27:
B = 3 in (32.0, 35.0], A = 4 in (35.0, 38.0]. Both 3 or more: **on**, right.

## What was tried

All offline numbers: `tune_kick_present.py` in this folder, replaying the rule on production's recorded kicks of the
ten open tracks (nine graded on checked truth), with the scoreboard's own grading. Mean balanced score, 0 to 100.

| Variant | Open tracks | Right while on / off | Kept? |
|---|---|---|---|
| Production: 1 kick within 2 s on each side (replay) | 80.6 | 98% / 63% | baseline |
| N kicks within W s on each side, W 1 to 3 s, N 1 to 4, kicks under a strength of 0.6 / 0.7 / 0.8 ignored, holes under 1 s filled (`sweep`, 160 settings) | best 87.4 (3 in 3 s, holes filled); 86 to 87 for about 15 settings | 90% / 84% | plateau, the strength filter adds nothing |
| Same with longer windows (`sweep2`): 3.5 to 5 s | 5 in 5 s 88.0, 4 in 4 s 87.4 | 87% / 89% | under 1 point over 3 in 3 s, longer memory: not taken |
| Kicks evenly spaced in the window (`sweep2`, `regular`) | 64.9 to 74.3 | 37-59% / 86-95% | dropped: our finder misses too many kicks for spacing to be stable |
| Production's rule, only near a dense run of kicks (`sweep3`, `dense_near`) | best 86.1 | 93% / 80% | dropped: edges better (0.57 s early), score lower |
| **3 in 3 s, graded** (`KickPresentStrictAudioAnalyzer`) | **86.9** (grade 1); **check 89.6** vs production 89.1 | 89% / 85% (open) | graded once, matched its replay; gate passed; dropped after the check |
| After the check, not graded: production's stretches kept whole if the strict rule holds inside them (`after_check`) | 84.5 (3 in 3 s), 85.4 (4 in 4), 85.6 (5 in 5) | 97% / 74% | next run |

Fitted constants: W and N only, on the open tracks. The score is flat around them (86 to 88 for any rate near one
kick a second and any window from 2.5 to 5 s); the strength threshold and the hole filling move it by less than
half a point.

## What is still open

- The real cause is upstream: the kick finder reports about 0.6 false kicks a second in passages without drums.
  Any rule built on its kick times trades "on" against "off". Fixing the finder would move `kick` too, which the
  work list forbids for this line (M05); it belongs to M10.
- The hysteresis shape (finding 6) keeps production's edges and its "on" accuracy and still gains about 5 points on
  the open tracks. Formula for the next run: take the stretches where production's rule is on; keep a stretch only
  if, somewhere inside it, B(s) >= N and A(s) >= N with W = N = 4 or 5. Live, this needs the decision to be made
  for a whole stretch, so the stretch must be known up to its first strict instant: with W = 5 s the first strict
  instant can be 5 s after the stretch starts, which the 5 s look-ahead just covers; to be checked.
- Whether it gains on the check tracks at all is unknown: production is already at 89 there.
- Message In A Bottle 274 s to 290 s: the truth says no kick during a fade-out where its own kick list has 27 kicks.
  If the owner hears a kick there, that stretch punishes every candidate (production included) for being right.
