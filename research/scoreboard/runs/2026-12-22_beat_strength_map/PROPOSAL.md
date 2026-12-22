# Proposal to the owner: `beat_strength` (run `2026-12-22_beat_strength_map`, 2026-12-22)

## What is proposed
`beat_strength` says how hard the drums hit on a beat. Today a soft beat still reads around half. With the new scale it
reads clearly low, while hard beats stay near 1, so lights driven by it would show more contrast. One constant changes.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `beat_strength` | 78.5 | 78.5 | 80.7 |

Production on the tracks tuned on: 77.0. Of the 20 songs, 16 are better, 2 equal, 2 lower.
Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Promote it into `music/BeatStrengthSignal.py`, and drop the earlier waiting proposal (`2026-12-08_beat_strength_decay`,
79.2 on the same check songs), which adds nothing on top of this one in the offline replay?

## What this result does not tell you
- No mode reads `beat_strength` yet, so nothing visible changes until one does, and nobody has seen it drive a light.
- The truth is one drum separation model's opinion (accepted by you on 2026-12-04).
- Pumped Up Kicks loses 3 points and Sucker for Pain 0.9; I have not looked into why.
- The cost on the Raspberry Pi is not measured. It is one changed constant, so none is expected.
