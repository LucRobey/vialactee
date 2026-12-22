# Proposal to the owner: `other_level` (run `2026-12-22_other_level_mid`, 2026-12-22)

## What is proposed
Fill the empty slot `other_level`: how loud the guitars, synths and keyboards are, with the drums left out. A mode could swell with the chords while other lights follow the kick and the bass.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `other_level` | - (`band_mid`: 55.9) | 64.8 | 67.8 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should `other_level` go into the main analyser, knowing that it also rises with a voice? Nothing else has to change there: it reads the bands that already exist.

## What this result does not tell you
- It hears a voice as if it were an instrument. Five songs with little singing average 81; the fifteen others 61.
- Weak on Sucker for Pain (35.6), Stayin' Alive (39.3), Sugar (42.2) and Sweet Child O' Mine (45.2).
- The score counts only the moments where two separation tools agree, 79% of the audible time on average.
- Without the look-ahead it would be about 0.12 s late.
- It depends on the input volume, and was not tested with a microphone or on the Raspberry Pi. Nobody has seen it drive a light.
