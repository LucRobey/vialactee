# Proposal to the owner: `brightness` (run `2026-11-29_brightness_bands`, 2026-11-29)

> **Decision: approved by the owner on 2026-11-29** ("yes") and promoted the same day into
> `music/BrightnessSignal.py`. The text below is the proposal as it was made; `candidate_as_graded.py` is the code
> that was graded.

## What is proposed
Today the `brightness` signal does not say whether the sound is dark or bright: it is a copy of another number, and it
barely moves with the music's real brightness. The proposal measures it: on each tick, where the weight of the sound
sits between low and high notes, taken from the 32 sound bands the analyzer already has. On the tracks tuned on, it is
typically 0.16 octave away from the exact measurement (an octave is a doubling of pitch, and a song usually moves over
about three), it ranks the ten songs from darkest to brightest in the same order, and it is on time. No mode reads
`brightness` today, so nothing you see on the lights changes until a mode uses it.

The scale is fixed, so a dark song reads dark: 0 is a sound centred at 100 Hz or lower (deep bass), 1 at 3.2 kHz or
higher (very bright), and 0.2 is one octave. In practice most of the music sits between 0.06 and 0.74, around 0.37.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `brightness` | 17.3 | 90.6 | 91.2 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

The score says how closely the signal follows the curve measured on the recording (100 = exactly). The truth is an
exact measurement on all 20 songs, not a tool's opinion. Nothing was fitted to the songs: the rule has no learned
number. On the open tracks the weakest song scores 88 and the best 94 (production: 1 to 50).

The score is lower than the signal deserves, because of the way the scoreboard lines up fast curves: it reads them
17 ms off. The exact measurement itself, placed at its exact time, only scores 95.1 there (99.2 when read one tick
later). I did not delay the signal to gain those points: the delay would be real on the lights.

## What I ask you
Shall this brightness replace the copied value in the main analyzer?

## What this result does not tell you
- **Nobody has seen it drive a light.** It changes with every drum hit (a kick pulls it down, a cymbal up). A mode
  that wants a slow colour change has to smooth it. With both curves smoothed over one second it still follows (97.5
  on the open tracks).
- **Deep bass is coarse.** One band covers everything from 20 to about 180 Hz, so very low sounds all count as about
  100 Hz. The signal reads slightly too bright on average (0.09 octave; 0.2 on the worst open song).
- **In silence the slot says "does not know"** (empty), like the truth, and not a number. Production today never
  leaves it empty once started. A mode that reads it must accept an empty value.
- **The scale (100 Hz to 3.2 kHz) is my choice**, not a measured one. It does not change the score. At most 3.3% of
  any open song reaches one of its two ends.
- **Live inputs:** like the six signals promoted on 2026-11-27, it waits exactly the look-ahead and does not correct
  for the delay of the sound capture or of the speaker. Only the audio-file road was replayed.
- **Cost on the Raspberry Pi is not measured.** On this PC the added code takes about 6 millionths of a second per
  tick (a whole tick takes about 1400).
- Promotion would mean moving the rule into `music/` and removing `brightness` from the copied signals, both yours to
  approve.
