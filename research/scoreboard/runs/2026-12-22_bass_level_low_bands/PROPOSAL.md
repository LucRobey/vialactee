# Proposal to the owner: `bass_level` (run `2026-12-22_bass_level_low_bands`, 2026-12-22)

## What is proposed
Fill the empty slot `bass_level`: how loud the bass line is, with most of the kick left out. A mode could breathe with the bass while another part of the lights follows the kick.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `bass_level` | - (`band_bass`: 62.4) | 62.1 | 79.7 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should `bass_level` go into the main analyser? It needs a small addition to `music/AudioIngestion.py`: keeping eleven frequencies it already computes.

## What this result does not tell you
- The score counts only the moments where two separation tools agree, 63% of the audible time on average.
- Piece of My Heart scores 3.9; the two tools barely agree there either.
- Without the look-ahead it would be about 0.07 s late.
- A low guitar or a kick with a long tail can still read as bass.
- It depends on the input volume, and was not tested with a microphone or on the Raspberry Pi. Nobody has seen it drive a light.
