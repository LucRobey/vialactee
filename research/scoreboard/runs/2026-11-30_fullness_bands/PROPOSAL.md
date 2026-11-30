# Proposal to the owner: `fullness` (run `2026-11-30_fullness_bands`, 2026-11-30)

> **Decision: approved by the owner on 2026-11-30** ("Yes, add it") and promoted the same day into
> `music/FullnessSignal.py`; `modes/` unchanged. The text below is the proposal; `candidate_as_graded.py` is the code that
> was graded. One change at the promotion: with less than 0.23 s of look-ahead the 0.5 s average looks at the past
> instead of waiting; at the 5 s of the installation the scores are those of the graded code.

## What is proposed
The `fullness` signal is empty today: nothing tells a mode whether the music is sparse or everything is playing. The
proposal fills it from the 32 sound bands the analyzer already has. They are grouped into 8 octaves; an octave counts
as busy when it is not far under its own usual loud level, and the signal is the share of busy octaves (0 = nothing,
1 = all eight). The usual level is learned while listening, with the 5 s of music not yet played, and old music fades
from it (half after one minute). **No installation mode reads `fullness` today** (searched `modes/` and the whole code
for the name), so adding it changes nothing visible.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `fullness` | - | 93.1 | 87.7 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

The score says how closely the signal's ups and downs follow a curve measured on the recording (100 = exactly). That
curve is an exact calculation on all 20 songs, not a tool's opinion. For comparison, using the `loudness` signal in its
place would score 65 on the tracks tuned on. On those tracks the candidate runs from 87 (Sucker for Pain, Piece of My
Heart) to 97 (Roadgame), with no delay visible in 50 ms steps. Half of the time it is within 0.02 of the measurement,
19 times out of 20 within 0.17 (a little more than one octave of the eight).

**The score is 5 points lower on the tracks not looked at.** The tracks tuned on differ from each other by 10 points,
so this is not a collapse, but expect about 88 on a new song rather than 93.

## What I ask you
Shall this `fullness` be added to the main analyzer?

## What this result does not tell you
- **Nobody has seen it drive a light.**
- **It sits at the top most of the time.** The measurement says "full" two thirds of the time, and so does the signal.
  It shows breaks, intros and thinning arrangements; it is not a lively meter.
- **Sparse moments are the least accurate.** When the measurement says half full or less (9% of the time), the signal
  is typically right (0.49) but 8 times out of 10 anywhere between 0.06 and 0.67.
- **The start of a song is weaker.** In the first 30 s it is on average 0.10 away from the measurement, against 0.04
  afterwards: it has heard too little to know what is loud for each octave. The measurement knows the whole song, which
  no live signal can.
- **A single bass note reads 3 octaves of 8, not 1.** The lowest bands of the front end are wider than an octave. In
  the same way, plain noise that is weak in the bass reads about 0.85, not 1.
- **Five numbers were chosen on the ten tracks tuned on** (how loud "usual" is, one minute of memory, and three
  margins: 6, 18 and 12 dB). Several hundred combinations were replayed offline; the
  results around the chosen one are flat (roughly 92 to 94), but the lower score on the other tracks may come partly
  from this.
- **Input volume.** Replayed offline with the sound turned down by 12 dB the score stays at 93, by 20 dB it is 91.
  A volume change in the middle of playing was not tested; with one minute of memory I expect a few minutes of wrong
  reading after a large drop. Two fixed limits remain (silence, and an octave too faint to count).
- **Songs one after the other.** Replayed offline back to back without a reset, in one order, the ten tracks tuned
  on score 94. A volume or style change much sharper than between these songs was not tried.
- **Rejected on purpose:** comparing with a fixed usual level per octave scored 95 offline, but fell to between 68 and 77
  with the sound turned down by 12 dB.
- **Cost on the Raspberry Pi is not measured, and this one is heavier than the last signals.** On this PC its own code
  takes 46 millionths of a second per tick (`loudness`: 3), and the scoreboard timed the whole step at 0.75 ms
  against 0.65 ms (+14%). Most of it is the memory of heard levels, which could probably be updated less often (not
  tried).
- Promotion would mean moving the rule into `music/`, which is yours to approve.
