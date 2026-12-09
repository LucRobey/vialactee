# Proposal to the owner: `beat_strength` (run `2026-12-08_beat_strength_decay`, 2026-12-08)

## What is proposed
`beat_strength` (how hard the drums hit around now) reads the low end of the music, so a bass or guitar note there
also looks like a drum hit. The change listens 100 ms after each rise: a drum hit has faded by then, a note has not,
and a note now counts half. On a guitar intro with no drums, the values at the beats drop by up to a third (0.34 to
0.26, 0.45 to 0.31 on Sweet Child O' Mine); full band hits stay at 1. Nothing else changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `beat_strength` | 78.5 | 77.6 | 79.2 |

Production on the tracks tuned on: 77.0. Gate: no other signal got worse, on the open tracks and on the check tracks.
On the check songs 7 are better, 2 equal, 1 lower by 0.5 (Flashback).

## What I ask you
Promote it into `music/BeatStrengthSignal.py`? The gain is small (+0.7 on both sets of songs) but held where nobody
tuned, and under your rule of 2026-12-01 a better result is used.

## What this result does not tell you
- The gain is small: under one point on both sets. Nobody has watched it drive a light.
- The truth is one drum separation model's opinion (accepted by you on 2026-12-04), and most beats are at its top
  value, so the score rests on a few weak beats per song.
- Long 808 kicks (Sucker for Pain, -1.6) ring like bass notes and now count a little less.
- Another One Bites The Dust loses 4 points, but its truth is nearly constant and its score is noise.
- The cost on the Raspberry Pi is not measured (on this PC no difference: 0.685 against 0.690 ms a step). At
  promotion the candidate's reading of production's private fields (the histogram and rings of `BeatStrengthSignal`)
  becomes a change inside that class.
- A different idea may gain as much on its own: retuning production's map (M22, offline +1.4, not graded).
