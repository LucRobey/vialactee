# Proposal to the owner: `vocal_level` (run `2026-12-29_strict_ear`, 2026-12-29)

## What is proposed
A second small network, strict about voices that are not there. `vocal_level` becomes the mean of the two. No other signal moves, and no light mode reads `vocal_level`, so no light changes.

## Results

| | Production, not looked at | Candidate, tuned on | Candidate, not looked at |
|---|---|---|---|
| `vocal_level`, 0 to 100 | 75.9 | 85.0 | 76.6 |
| shows a voice with nobody singing | 5.5% | 0.9% | 4.2% |

Gate: no other signal got worse.

## What I ask you
Should it go into the main analyser, on the branch `january`?

## What this result does not tell you
- Flashback gets worse (6 to 12%), and Sugar is still wrong 18% of the time.
- `vocal_present` does not change.
