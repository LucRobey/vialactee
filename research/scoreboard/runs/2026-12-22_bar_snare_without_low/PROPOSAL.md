# Proposal to the owner: `bar_position` (run `2026-12-22_bar_snare_without_low`, 2026-12-22)

## What is proposed
To find beat 1, the analyser listens for the snare on beats 2 and 4. A kick with a bright sound on top was taken for a
snare, which put the count one beat off. The change takes the low end of a hit into account, so a kick stays a kick.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `bar_position` | 82.4 | 74.8 | 85.3 |

Production on the tracks tuned on: 72.8. Of the 20 songs, 13 are better, 4 equal, 3 lower (Genesis -2.3 at most).
Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Promote it into `music/BarPositionSignal.py`?

## What this result does not tell you
- About half of the gain on the check songs is Bohemian Rhapsody (+15.4); without it they gain 1.5.
- Roadgame goes from 66 to 80, but is still one beat late from 113 to 133 s.
- Nobody has seen it drive a light, and the Raspberry Pi cost is not measured (a few operations per beat).
