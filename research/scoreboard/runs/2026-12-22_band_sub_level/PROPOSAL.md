# Proposal to the owner: `band_sub` (run `2026-12-22_band_sub_level`, 2026-12-22)

## What is proposed
Fill the empty slot `band_sub`: how strong the sounds under 60 Hz are, the ones you feel more than you hear. A mode could
then tell a deep electronic bass from an ordinary bass line, which no signal does today: on Plastic People, 46 loud
seconds have a strong bass and almost nothing deep.

It needs a small addition to `music/AudioIngestion.py`, the audio front end: keep the energy of four frequencies it already
computes and throws away. Nothing it gives today changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `band_sub` | - | 97.9 | 96.5 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should `band_sub` go into the main analyser, with the four added values in the audio front end?

## What this result does not tell you
- The score is high because the truth is the same measurement made offline. It checks the value and its timing, no more.
- The limit at 60 Hz is soft: a strong note at 65 Hz still reads fairly high (0.77 against 0.93 for a 40 Hz one).
- A microphone or sound card that cuts the deep sounds will make it read low. Not tested.
- Cost: about 8 microseconds a tick on the PC for the lab version. Not measured on the Raspberry Pi.
- No mode reads it yet, so nothing changes on the lights until one does.