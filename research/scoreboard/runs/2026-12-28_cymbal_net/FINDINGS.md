# Findings of run `2026-12-28_cymbal_net`: `cymbal` (2026-12-28)

## What I found
1. **It fails on songs never tuned on.** Pooled F1 70 on the open songs, 17 on the check songs; the plan asked for 50.
2. **The reason is the hi-hat.** Of the 438 answers no tool hears as a cymbal, 87% fall on a hi-hat of ADTOF. Nightcall (142), Nobody Rules the Streets (100) and Palladium (63) hold most of them: electronic songs with loud, long hi-hats and no crash or ride.
3. **In the three check songs that do hold cymbals** it finds 49 of 79 (62%), with 73 false alarms: F1 49.
4. **The tuning songs hid it.** Four of the ten hold nearly all the cymbals; on the other six the false alarms were 85, against 365 on the check songs without cymbals.

![cymbal](TRACKS_cymbal.png)

## The mathematics
As music/SnareSignal.py: x = ln(1 + bands) less its own 3 s level, and its rise over 3 ticks; h = GRU(tanh(A x + a), h); score = c.h + d. 80 cells.

## What was tried
Nine networks on the open songs: larger, slower to answer, fine notes, more weight on cymbals (PLAN.md). On the open songs they lie between 51 and 73.

## Reliability
- 79 confirmed hits in three check songs: little. The false alarms, 438, are not in doubt.
- "Hi-hat" or "cymbal" rests on ADTOF; an open hi-hat and a ride sound alike, and LarsNet only confirms cymbals.

## Next
A cymbal rings longer than a hi-hat. A rule that asks for the ringing (1 s) would answer late; as a light effect it may be enough to fire on crashes only. The check songs have been read: a next run needs other songs with cymbals to check on.
