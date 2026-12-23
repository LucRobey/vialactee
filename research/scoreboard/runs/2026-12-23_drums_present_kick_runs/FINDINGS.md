# Findings of run `2026-12-23_drums_present_kick_runs`: `drums_present` (2026-12-23)

## What I found
1. "The kick keeps coming, drums are sounding, and there is a beat" is enough to say that drums play. On the check songs, with the look-ahead: drums reported 8.5% of the time when there are none, 6.2% of the drums missed. `kick_present` read as it is: 18.4% and 2.5%.
2. The drums level removes most of the false answers: bass notes taken for kicks in calm passages have little of it. Sweet Child O' Mine goes from 39% wrongly on to 0%, Where Is My Mind from 27% to 0%.
3. Nearly all the wrong time left on the check songs is one passage: Pumped Up Kicks, 194 to 204 s. Both separation tools find no drums there, and the analyzer hears two kicks a second. Nobody has listened to it.
4. Bohemian Rhapsody misses 36% of its drums: `no_beat` is on for 68% of the missed time and no kick is found for 48% of it.
5. Without the look-ahead it is weaker: 18.8% wrongly on and 4.4% missed on the check songs, about 1.1 s late when the drums enter and 1.2 s when they stop (open songs). `no_beat` needs the future, so this replay does without it.

## The mathematics
Inputs, all already in the analyzer: the confirmed kicks (times `t_i`), the drums level `d(t)` from 0 to 1 (how strongly the sound jumps, low notes counting more), and `no_beat`. `s` is the instant the speakers play, `L` the look-ahead (5 s; 0 = real time).

A kick alone proves little, so it counts only with company:

    t_i counts  if  another kick lies within 2 s of it

Between two such kicks the drums are held on, unless they are 2 s apart or more:

    before = last counting kick at or before s
    after  = next counting kick already heard, or s + L when there is none
    A = ( after - before < 2 s )

The drums must also be sounding. `D` is the mean of `d` over 2 s, centred on `s` (the last 2 s when the future is not known):

    B = ( D > 0.15 )

    drums_present = A and B and not no_beat

The truth: in seven songs, what the owner said (drums = kick stretches). In the others, only the moments where two separation tools and the kick lane give the same answer. A passage with hi-hats alone is therefore not graded, and the rule says "no drums" there.

## One moment, worked through
Sucker for Pain, where the drums stop at 44.4 s and return at 58.4 s. At `s` = 46 s: `before` = 44.03, `after` = 49.05, so `after - before` = 5.02 s, not under 2: A is false, the answer is "no drums", right. At `s` = 50 s: the kicks found at 49.05 and 50.63 are 1.58 s apart, so both count and A is true; `D` is near 0.27, above 0.15; `no_beat` is off. The answer is "drums", wrong: two sounds that are not a kick were taken for one.

## What was tried
Offline replay on the open songs (`tune.py`, `tune2.py`), wrongly on % / missed %:

| Rule | With the look-ahead | Real time | |
|---|---|---|---|
| kicks closer than 2 s, nothing else | 9.0 / 4.8 | 20.4 / 3.6 | base |
| four kicks near, gap 4 s (the rule of `breakdown`) | 20.6 / 0.7 | 33.8 / 3.6 | dropped |
| **two kicks near, gap 2 s, level over 0.15, not `no_beat`** | **3.9 / 6.0** | **13.0 / 4.0** | kept |
| same, level over 0.05 | 3.9 / 5.6 | 14.4 / 3.6 | flat around the constant |
| best of 448 for the look-ahead (six kicks near, gap 4 s) | 2.8 / 4.7 | - | dropped: chosen without the song it is graded on, 7.5 / 4.5 |
| best of 224 for real time (two kicks near, gap 1.5 s) | - | 9.5 / 5.6 | dropped: 12.1 / 5.8 when chosen without the song |

The graded candidate (`cycle grade`) gives 4.0 / 6.5 on the open songs, as the replay said.

## What is still open
- Real time: a faster "the drums have stopped" than 2 s of waiting. Idea: compare the time since the last kick with the usual time between kicks, instead of a fixed 2 s.
- Hi-hats or percussion without a kick.
- The check was a little less blind than usual: see the end of PLAN.md.
