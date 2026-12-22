# Proposal to the owner: `vocal_level`, `other_level` (run `2026-12-22_voice_timbre`, 2026-12-22)

## What is proposed
Fill `other_level` (guitars, synths, keyboards) with the version corrected by a voice detector. Keep `vocal_level` in the lab: it is not reliable enough yet.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `vocal_level` | - (plain middle bands: 47.6) | 69.0 | 57.9 |
| `other_level` | - (first run, not corrected: 67.8) | 68.0 | 71.2 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should the corrected `other_level` go into the main analyser, with `vocal_level` left empty until it is better?

## What this result does not tell you
- `vocal_level` hears a voice in songs that have almost none (Flashback, Palladium): moving synths look like singing.
- `other_level` stays weak on Sucker for Pain (36.0), Stayin' Alive (44.4) and Sugar (51.6), and loses 11 points on Flashback.
- The voice detector learned from ten songs only.
- The scores count only the moments where two separation tools agree.
- Without the look-ahead `other_level` would be about 0.12 s late. Not tested with a microphone or on the Raspberry Pi. Nobody has seen it drive a light.
