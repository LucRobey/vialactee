# Proposal to the owner: `drums_level`, `drums_present` (run `2026-12-22_drums_level_rises`, 2026-12-22)

## What is proposed
Fill the empty slot `drums_level`: how loud the drums are at each instant, jumping at each hit and fading in a fraction of a
second. Unlike `kick_level`, it hears the snare and the other drums too. A mode could follow the drums rather than the whole music.

`drums_present` is in the results because the same run tried it. It is not proposed: it is close to a coin toss on five songs, and its truth comes from one tool only.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `drums_level` | - | 74.6 | 78.0 |
| `drums_present` | - | 77.2 | 71.8 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should `drums_level` go into the main analyser, leaving `drums_present` empty for now?

## What this result does not tell you
- The score counts only the moments where two separation tools agree, 64% of the audible time on average.
- Sucker for Pain is weak (40.7); the song has almost no drums according to both tools.
- A hard attack of a guitar or a voice can read as drums. Not measured.
- It depends on the input volume, and was not tested with a microphone.
- Cost: about 3% more per tick on the PC. Not measured on the Raspberry Pi.
- Nobody has seen it drive a light yet.