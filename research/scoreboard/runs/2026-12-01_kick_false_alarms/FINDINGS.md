# Findings of run `2026-12-01_kick_false_alarms`: `kick` (2026-12-01)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

**Result: proposed.** "A kick must die away" lifts `kick` from 75.2 to 81.5 on the open tracks and from 84.7 to 87.2
on the check tracks. `kick_present` (81.0 to 88.3) and `no_beat` (84.0 to 86.1) improve on the open tracks with it.

## What I found

1. **Most invented kicks are inside kick passages, not outside.** On the ten open tracks production reports 4489
   kicks, 931 of them not within 50 ms of a truth kick. Of these, most fall inside the stretches where the
   truth has a kick: Genesis 190 of 218, Come Together 188 of 195, Another One Bites The Dust 133 of 137, You Know I'm
   No Good 98 of 103. The ones outside kick passages (Sucker for Pain 50, Roadgame 60) are those that made
   `kick_present` stay on (runs `2026-12-01_kick_present_strict` and `_hold`).
2. **They are not kicks found a little late.** Only a handful lie 50 to 80 ms from a truth kick; most are 120 ms or
   more away, and they sit on the off-beats: in Another One Bites The Dust 102 of 133 on the half or three-quarter of
   the beat, in Genesis 88 of 190 on the three-quarter. A guess, consistent with these songs: bass notes.
3. **Their loudness does not give them away, their decay does.** Inside kick passages invented kicks are almost as
   strong as real ones (Genesis: stream 3120 against 3860). But 150 ms after the peak, the level of the three lowest
   bands has fallen to a third for a real kick (median 0.33 of its peak level) and only to 0.72 for an invented one.
   A real kick has the faster decay in 87% of real/invented pairs (all open tracks pooled). Two other features were
   measured and help little: the attack above the 8th band (55%) and the share of the lowest band (61%).
4. **One test, one threshold.** Keeping a kick only if the low level 150 ms later is at most 70% of its level at the
   peak: 81.6 in the replay, 81.5 graded. Found 83.5% of the truth kicks (production 85.8%); 82.1% of what it reports
   is real (production 71.0%). It reports 3889 kicks instead of 4489.
5. **Where it helps:** Roadgame 60 to 87, Genesis 49 to 65, Another One Bites The Dust 77 to 85, You Know I'm No Good
   76 to 83, Sucker for Pain 78 to 83. Elsewhere it changes less than a point; Piece of My Heart loses 1 (62).
6. **It carries to the check tracks** (87.2 against 84.7), unlike the two `kick_present` rules of the same day (they
   only removed kick-free stretches, which the check tracks hardly have; this removes bass notes, which they have).
7. **Limit seen on a made-up song:** a held note that is replaced at once by another one leaves the analysis window
   as the new one comes in, which looks like a decay: 3 of 7 such notes still count as kicks (production 7 of 7);
   notes that start after a short silence: 0 of 8 (production 8 of 8); short thumps: 8 of 8 kept.

## The mathematics

Production's kick finder (`music/BandKickSignals.py`) is unchanged and runs first. On each tick it looks at the
analyzer's kick stream y (the rise of the three lowest bands, the lowest weighted 2) and calls the previous tick k a
kick candidate when:

    y[k] > y[k-1]  and  y[k] >= y[k+1]              a local peak
    y[k] > 4 · avg                                   avg: the stream's average over about the last second
    y[k] > 0.5 · peak                                peak: the recent loudest value, halving in 4 s without a louder one
    2 · rise_0[k] >= 0.25 · y[k]                     a good part of the rise is in the lowest band
    t_k - t_last >= 0.09 s                           not within 90 ms of the previous candidate

The new step. Let L(j) be the level of the three lowest bands on tick j (the sum of their values in the audio front
end, roughly 20 Hz to 100 Hz):

    L(j) = b_0(j) + b_1(j) + b_2(j)

Take the level at the hit as the larger of the peak tick and the next one (the band levels lag the rise by a tick):

    L_hit = max( L(k), L(k+1) )

and the level a = 150 ms later (9 ticks at 60 a second):

    L_after = L(k + 9)

The candidate is a kick only if the low end has died away enough:

    kick(k)  if  L_after <= 0.7 · L_hit

Constants: a = 0.15 s (6 and 12 ticks were worse: 79.6 and 79.0 against 81.6), 0.7 (0.6 gives 80.2, 0.8 gives
80.8). The kick keeps its time t_k and its strength y[k] / peak; only the decision waits 150 ms, inside the 5 s of
look-ahead. The refractory time counts from the candidate, not from the confirmed kick, because it must be decided
before the decay is known.

Why it works: a kick drum is a short hit whose low thump dies in about 100 to 200 ms; a bass note keeps its level
for as long as it is held. The truth's own kicks (drum model on the separated drum track, M2 when a low-band peak of
the mix agrees) are graded within 50 ms.

## One moment, worked through

Another One Bites The Dust, around 60 s (measured; L in the units of the front end):

| Time | Truth | Stream y | L_hit | L_after (150 ms) | L_after / L_hit | Decision |
|---|---|---|---|---|---|---|
| 60.017 s | no kick | 2855 | 4758 | 4758 | 1.00 | refused (was a kick in production) |
| 60.133 s | no kick | 2790 | 5315 | 6097 | 1.15 | refused (was a kick in production) |
| 60.283 s | kick | 3524 | 6563 | 243 | 0.04 | kept |
| 60.817 s | kick | 5766 | 7633 | 391 | 0.05 | kept |
| 61.383 s | kick | 5280 | 9075 | 2931 | 0.32 | kept |
| 63.450 s | kick | 4362 | 5398 | 5649 | 1.05 | refused: a real kick lost (a bass note held over it) |
| 63.833 s | no kick | 3712 | 4885 | 2819 | 0.58 | kept: an invented kick that does decay |

The first two are as strong as the real kicks after them; only their decay (none) tells them apart. The two last rows
are the test's errors, one of each kind.

## What was tried

Offline: `tune_kick_fa.py` in this folder replays production's finder exactly on a capture of the open tracks (the
same kicks, tick for tick; replay 75.2 = production in `OPEN.md`) and grades with the scoreboard's own grading.

| Variant | Open tracks (F1) | Found / right | Kept? |
|---|---|---|---|
| Production | 75.2 | 85.8% / 71.0% | baseline |
| A loud-peak memory of 10 to 80 s, kicks under 5% to 40% of it refused (`sweep`, 28 settings) | best 77.2 (40 s, 40%) | 83.9% / 75.3% | helps outside kick passages only (Sucker for Pain, Roadgame), costs Piece of My Heart |
| Production's peak halving in 6 to 20 s instead of 4 s (`sweep`) | best 76.6 (20 s) | 81.9% / 76.3% | same story, less |
| Decay test, 6 / 9 / 12 / 15 ticks, threshold 0.4 to 0.9 (`sweep_decay`) | best 81.6 (9 ticks, 0.7); 80.2 to 81.6 at 9 ticks for 0.6 to 0.8 | 83.5% / 82.1% | **kept** |
| Decay test plus the long-memory peak (`sweep_decay`) | 82.1 | 83.3% / 83.1% | under 1 point more, one more constant: not taken |
| **Graded:** decay 150 ms, 0.7 (`KickDecayAudioAnalyzer`) | **81.5**; check **87.2** (production 84.7) | | proposed |

Features measured and not used (`separate`): attack above the 8th band (real kicks have more, in 54% of pairs),
share of the lowest band (61%). Fitted constants: the delay (9 ticks) and the threshold (0.7), on the open tracks;
flat in the threshold, peaked in the delay (6 and 12 ticks lose 2 to 3 points).

## What is still open

- Kicks under a held bass note do not decay and are lost (63.45 s above). A decay measured on the lowest band alone,
  or on the change of the level rather than the level, might keep them: not tried.
- Piece of My Heart (live) misses half its kicks: production's tests refuse them (weak low-band share, 0.32 for real
  kicks there against 0.5 to 0.7 elsewhere); a separate fault.
- Come Together and Genesis stay near 65: about half of what is still invented there sits on the beat; the truth on
  these songs may itself miss kicks (not checked by ear).
- With the bass notes gone, a third `kick_present` rule might now gain on the check tracks too: to measure after the
  owner's decision, not before.
- `no_beat` on the check tracks is only known not to be worse by more than 1 point.
