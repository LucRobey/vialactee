# Proposal to the owner: `fullness` (run `2026-12-08_fullness_sparse_memory`, 2026-12-08)

## What is proposed
The `fullness` signal would read its memory of how loud each part of the spectrum usually gets 4 times a second instead
of 60 times a second. It still listens on every tick; only the reading is spaced out. The lights would see the same
signal (it moves by 0.0001 on average, at most 0.13 for an instant in the first half-minute of a song), and the
analyzer would do a little less work: on this PC the signal's own code goes from 41 to 27 millionths of a second per
tick, and the whole listening step from 0.585 to 0.562 ms (4% less). Modes do not change.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `fullness` | 87.7 | 93.1 | 87.6 |

Gate: no other signal got worse, on the open tracks and on the check tracks.
Production on the tracks tuned on: 93.1. No song moved by more than 0.3 point (Where Is My Mind, 83.1 -> 82.8).

## What I ask you
Shall the memory of `fullness` be read 4 times a second in `music/FullnessSignal.py`?

## What this result does not tell you
- **The saving on the Raspberry Pi is not measured.** On this PC it is 14 millionths of a second per tick, a few percent
  of the whole step. On the Pi the gain is probably larger in time but the share should be similar (a guess).
- **The rest of the signal costs as much as before** (27 millionths of a second per tick here: 12 to measure the
  arriving octaves, 9 to write the slot, 7 left for the memory). Making those cheaper means changing code that was
  not part of this idea.
- Nothing was tuned: 15 ticks was chosen as "a few times a second"; reading every 6 or every 30 ticks gives the same
  score and the same cost.
- Nobody has seen it drive a light; the change is too small to show, which is the point.
