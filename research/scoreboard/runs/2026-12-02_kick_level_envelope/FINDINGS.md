# Findings of run `2026-12-02_kick_level_envelope`: `kick_level` (2026-12-02)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

**Result: proposed.** A new `kick_level` follows the truth at 67.9 on the open tracks and 68.1 on the check tracks.
The best stand-in, the lowest band of the analyzer, scores 59.7 and 63.4.

## What I found

1. **The truth is a sharp spike at each kick.** In the kick band of the separated drums, a kick reads about -15 dB
   and falls to about -45 dB within 150 ms, then to -60 to -75 dB before the next one (Another One Bites The Dust,
   60 s to 61.5 s). The three lowest bands of the analyzer swing only about 18 dB over the same stretch: the bass
   fills the gaps.
2. **A kick envelope follows it better than any level.** Jump to the low level at each kick of the production finder,
   then fall 200 dB a second: 66.6 in the replay, against 57.9 for the lowest band. Falls of 150 to 200 dB a second and
   floors 45 to 60 dB under the loudest kick give 65 to 67.
3. **The level above its own bed catches what the finder misses, but is poor alone.** The low level minus its lowest
   value within a quarter second either side scores under 49 alone; blended with half the envelope it brings 2 points
   (68.8 in the replay), most on Piece of My Heart (47 to 56), where the finder misses half the kicks.
4. **One tick matters.** Written "at least 5 s" after it was heard, which with the clock's rounding is 301 ticks, the
   signal scored 64.7; written at the tick closest to 5 s, 67.9, equal to the replay song by song. The grader tries
   lags in steps of 50 ms, so a 17 ms delay cannot be absorbed. This supports the standing question about the band
   levels of `music/BandKickSignals.py`, which use the "at least" rule.
5. **It holds on the check tracks** (68.1). The spread between open songs is large (54 to 80), so the check number
   agrees well.
6. **Two-speed falls** (fast down to 35 dB under the hit, then slow) gained under a point: not taken.

## The mathematics

Everything is in decibels and computed for each tick e of the music when it reaches the speakers (the audio was heard
5 s earlier, so the quarter second after e and the kicks confirmed after it are known).

The low level, from the three lowest bands b0, b1, b2 of the front end (roughly 20 to 100 Hz):

    L(e) = 10 · log10( b0(e) + b1(e) + b2(e) )

How far it stands above its bed, the lowest level within B = 0.25 s either side:

    excess(e) = L(e) - min{ L(j) : |t_j - t_e| <= B }

A kick envelope. At a kick of the production finder (time t_e) it takes the level of the hit, the larger of that tick
and the next (the band levels lag the rise by a tick):

    env(e) = max( L(e), L(e+1) )                        at a kick
    env(e) = env(e-1) - F · (t_e - t_{e-1})              otherwise, F = 200 dB a second

and a reference, the loudest kick heard, which forgets R = 0.5 dB a second:

    ref(e) = max( ref(e-1) - R · (t_e - t_{e-1}), env(e) at a kick )

The envelope is counted only above a floor D = 60 dB under that reference:

    above(e) = max( env(e), ref(e) - D ) - ( ref(e) - D )            0 to about 60 dB

The value written, scaled to 0..1 (S = 30 dB, the excess of a strong kick; W = 0.5, the share of the envelope):

    kick_level(e) = clip( ( excess(e) + W · above(e) ) / ( S + W · D ), 0, 1 )

The truth it is compared with: the 30 to 150 Hz level of the drum stem of Demucs (`curves.kick_db`), on the moments
where it is within 6 dB (after their usual gap) of the same level on the drum stem of Open-Unmix
(`curves.kick_agree`). The grade is the correlation at the best lag within 1 s (steps of 50 ms). The scale of the
value does not matter, only its shape.

## One moment, worked through

Another One Bites The Dust, the kick at 60.30 s (measured; L in dB on the front end's scale, truth in dB):

| Time | L | bed | excess | value | truth |
|---|---|---|---|---|---|
| 60.25 s | 35.5 | 23.0 | 12.5 | 0.21 | -47.6 |
| **60.30 s (kick)** | 38.2 | 21.6 | 16.6 | **0.75** | -14.6 |
| 60.35 s | 35.2 | 20.3 | 14.9 | 0.63 | -15.5 |
| 60.40 s | 27.8 | 17.0 | 10.8 | 0.48 | -28.9 |
| 60.50 s | 23.0 | 12.0 | 11.0 | 0.32 | -51.5 |
| 60.65 s | 17.0 | 11.7 | 5.3 | 0.09 | -62.3 |

At the kick: excess 16.6 dB; the envelope jumps to 38.6 dB (the larger of 38.2 and the next tick), 56.3 dB above the
floor (the reference, the loudest recent kick, is about 42.6 dB, so the floor is about -17.4 dB). Value:
(16.6 + 0.5 · 56.3) / (30 + 0.5 · 60) = 44.8 / 60 = 0.75. Then the envelope falls 200 dB a second (10 dB every
50 ms) and the excess shrinks: 0.63, 0.48, 0.32, 0.09, while the truth falls from -15 to -62 dB.

## What was tried

Offline: `tune_kick_level.py`, replaying on the capture of the open tracks (run `2026-12-01_kick_false_alarms`) with
today's kick finder, graded as the scoreboard does (nine open tracks with checked truth; Sucker for Pain is not).

| Variant | Open tracks | Kept? |
|---|---|---|
| Lowest band in dB (the stand-in) | 57.9 (scoreboard: 59.7) | baseline |
| Lowest 1 to 6 bands in dB | 55 to 58 | no |
| Kick envelope, falls 40 to 400 dB/s, floor 30 to 60 dB, kick loudness from the low level or the kick stream (72 settings) | best 66.7 (200 dB/s, 60 dB); 65 to 67 for falls of 150 to 200 dB/s | yes |
| Low level only within 0.1 to 0.3 s after a kick (gated) | under the envelope | no |
| Level above its bed, 0.15 to 1 s, 1 to 4 bands, centred or before (40 settings) | 42 to 48 | not alone |
| Above its bed + 0.25 to 1 × envelope | best 68.8 (0.25 s, 0.5) | yes |
| Two-speed fall (54 settings) | best 67.5 | under 1 point more: no |
| Final formula with the 0..1 scale, reference forgetting 0 to 1 dB/s | 67.8 to 68.1 | 0.5 dB/s |
| **Graded:** written "at least 5 s" late | 64.7 | timing fault, fixed |
| **Graded:** written at the closest tick (`KickLevelAudioAnalyzer`) | **67.9**; check **68.1** | proposed |

Fitted constants: B, F, D, W (S and R only scale and safety). Flat in F and D around the chosen values, about one
point either way in B and W.

## What is still open

- The weak songs are where the kick finder misses kicks (Piece of My Heart) or the drums are dense and electronic
  (Genesis): the envelope only knows the kicks the finder confirms.
- The truth itself: the two separation models agree on 20% to 75% of the time depending on the song.
- The band levels and the `kick` slot of `music/BandKickSignals.py` are written one tick late (the "at least" rule);
  for a level that changes fast this costs points (finding 4). A separate fix, the owner's question since 2026-11-29.
