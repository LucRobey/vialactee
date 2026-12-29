# Proposal to the owner: `vocal_level`, `bass_present`, `layers` (run `2026-12-29_family_ear`, 2026-12-29)

## What is proposed
One small network that hears voice, bass, drums and the rest together. `vocal_level` becomes its answer; it gives `bass_present` a small push; `layers` follows. No light mode reads any of the three, so no light changes.

## Results (0 to 100)

| Signal | Production, not looked at | Candidate, tuned on | Candidate, not looked at |
|---|---|---|---|
| `vocal_level` | 70.0 | 86.7 | 75.9 |
| `bass_present` | 87.3 | 84.2 | 87.8 |
| `layers` | 60.8 | 66.5 | 61.1 |

Gate: no other signal got worse.

## What I ask you
Should it go into the main analyser, on the branch `january`?

## What this result does not tell you
- False voices are not rarer: 5.5% of the time without a voice, 5.1% before.
- The gains of `bass_present` and `layers` are too small to be sure of.
