# Proposal to the owner: `beat` (run `2026-12-09_slow_beats`, 2026-12-09)

## What is proposed
On slow songs that the analyzer hears at double speed (Come Together, Sucker for Pain, Hotel California, Where Is My
Mind), the lights flash twice per real beat today: every true beat, plus one halfway between. The change plays every
other beat on those songs, and picks the half where the hats and snares are, so the flashes land on the real beats.
It switches on only where the tempo judge already reports half the tempo, and only for beats at 140 BPM or faster.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `beat` | 90.7 | 93.6 | 94.9 |

Production on the tracks tuned on: 90.3. Gate: no other signal got worse, on the open tracks and on the check tracks;
`bar_position` goes up (65.3 -> 68.0 open, 71.5 -> 71.9 check). Song by song: Sucker for Pain 66 -> 98, Where Is My
Mind 65 -> 93, Hotel California 71 -> 87, Come Together 71 -> 83; Piece of My Heart 90 -> 78, Bohemian Rhapsody
84 -> 82; the 14 other songs unchanged.

## What I ask you
Promote it into `music/BeatPlanner.py`, accepting that the really fast Piece of My Heart then flashes on every other
beat (as its tempo number already is halved)?

## What this result does not tell you
- Nobody has watched it on the lights yet.
- Piece of My Heart loses 12 points: the judge takes it for a doubled slow song. Sparing it needs the bass test of
  M21 (a bass spectrum in the front end); offline it would add under a point overall.
- Come Together is better but not fixed (83): for a fifth of the song the judge does not say "half".
- Bohemian Rhapsody loses 2 points on the check songs; not looked into.
- The cost on the Raspberry Pi is not measured. On this PC: about 0.02 to 0.08 ms more per step (production 0.65 to
  0.72 ms), within the noise of the measure.
- At promotion, the candidate's reading of production's private fields (the planner's queue and chain, the judge's
  `half`) becomes a change inside `BeatPlanner`, which would read the judge through the analyzer.
