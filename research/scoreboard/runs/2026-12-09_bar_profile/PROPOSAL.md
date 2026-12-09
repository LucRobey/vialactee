# Proposal to the owner: `bar_position` (run `2026-12-09_bar_profile`, 2026-12-09)

## What is proposed
The installation counts the beats 1-2-3-4 but often takes the 3 for the 1, because the drums sound the same on both.
Chords usually change on the 1. With this change it also listens for new notes, and starts the bar there.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `bar_position` | 72.4 | 71.1 (production 67.6) | 81.7 |

13 songs of 20 gain, 3 stay, 4 lose (Plastic People -3.6 at worst). The big winners: Nobody Rules the Streets 46 -> 92,
Flashback 64 -> 86, Message In A Bottle 42 -> 59, You Know I'm No Good 70 -> 88, Sugar 75 -> 91.
Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should this rule be added to `music/BarPositionSignal.py`?

## What this result does not tell you
Nearly half of the gain on the songs not looked at comes from one song (without it: +5.3 instead of +9.3). On songs with
few chords it helps little or costs a little. The cost on the Raspberry Pi is not measured (a running sum of 12 numbers
per tick, a little more per beat; +17% on the PC listener step in one timing, where timings of this size have been noise
before). No mode reads `bar_position` today, so nothing changes on the lights until one does.

At promotion: the counter reads the front end's `chroma_values`; nothing private is read.
