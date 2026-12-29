# Findings of run `2026-12-29_strict_present`: `vocal_present` (2026-12-29)

**Result.** All three limits written before the check are met, so it is proposed.

| Ten check songs | Now | This run | Limit written before |
|---|---|---|---|
| yes with nobody singing, live sound | 4.7% | 4.0% | at most 4.3% |
| no while someone sings, live sound | 32.7% | 29.5% | at most 33.7% |
| official score | 80.4 | 83.6 | at least 80.4 |
| changes a minute | 15 | 17 | |

![Song by song](TRACKS_vocal_present.png)

## What I found
- **The score exaggerates the gain.** Flashback gives +16 points, but it has 5 seconds of singing. Without it the mean of the eight other songs rises by 1.5 points, not 3.2.
- Where Is My Mind (+7) and Stayin' Alive (+5) gain for a better reason: much more of their singing is found (missed 65 to 52%, 52 to 45%, live sound), and Stayin' Alive has half the false voices (14 to 7%).
- **Sugar gets worse**, 2 to 7% of false voices with live sound. The ears already hear a voice there that the separation tools do not. Nightcall misses a little more (29 to 31%).
- **A part of the gain is speed.** The ears answer about 0.1 s sooner than today's two networks. Made 0.1 s later, the candidate has 5.3% of false voices and 31.1% missed: more false voices than today (`explain.py`).
- On the open songs, which all the networks learned from, there is almost no change (83.7 to 84.3).
- `layers` goes from 60.5 to 61.4 on the check songs. Nothing else moves in the 20 songs.

## The mathematics
Twenty times a second, with s the score of today's two networks, e the "voice" answer of the strict ear (both above 0: rather yes), and L the level of the voice, 0 to 1, the mean of the two ears:

```
vote = ( 2 s + e + 10 (L - 0.3) ) / 3
vocal_present becomes yes when vote > 2.45, and no again when vote <= 1.95
```

- 2 s: the two networks of today keep one vote each; e is the third;
- 10 (L - 0.3): 0.3 is the level from which a voice counts as shown; 10 brings the level to the size of the other answers;
- two limits instead of one, so that a vote near the limit does not flicker;
- the limits were chosen for 6% of false voices on the 49 folder songs (6.9% today).

The truth: the voice track of a separation tool is above a fixed distance from the loudness of the song, for long enough. Only moments where two tools agree are graded.

## One moment, worked through
Where Is My Mind, 197.8 s, inside 1.9 s of singing that today's answer misses (`moment.py`):

```
s = 0.81    today: 0.81 < 1.5, so no
e = 4.39    L = 0.72
vote = (1.62 + 4.39 + 4.2) / 3 = 3.4 > 2.45, so yes
```

## What was tried
Offline, on songs the networks never heard: `vote2.py` (which networks vote), `vote3.py` (weights), `vote4.py` (two limits), `vote5.py` (waiting, averaging). At 6% of false voices, folder songs:

| Vote | Missed | |
|---|---|---|
| today's two | 21.1% | |
| with the strict ear | 17.7% | |
| with the strict ear and the level | 16.3% | 26 changes a minute, 21 today |
| **the same, two limits 0.5 apart** | 17.1% | kept, 23 changes a minute |
| two limits 1.5 apart | 19.3% | steadier, but the gain is mostly gone |
| averaged over 0.25 s | 19.4% | too late |

Other weights give 14.5 to 17% (`vote3.py`, one limit): flat, so nothing was tuned finely. The open songs were graded once, and the check songs once.

## What is still open
- Sugar: what do all the networks hear? Someone should listen there.
- The check songs were also read by two earlier runs today. Nothing here was chosen from them, but they are less fresh than they were.
- How it looks on lights: no mode reads it.
- The cost was not measured apart. The lab found no difference for the whole step.
