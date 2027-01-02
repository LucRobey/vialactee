# Proposal to the owner: `vocal_present` (run `2026-12-29_strict_present`, 2026-12-29)

## What is proposed
The network that is strict about false voices, already in the main analyser for `vocal_level`, also helps answer "is someone singing?". The analyser then says yes a little less often when nobody sings, and finds more of the singing. `layers` counts this answer, so it moves a little too. No light mode reads either, so no light changes.

## Results

| | Production, not looked at | Candidate, tuned on | Candidate, not looked at |
|---|---|---|---|
| `vocal_present`, 0 to 100 | 80.4 | 84.3 | 83.6 |
| says yes with nobody singing (live sound) | 4.7% | 4.1% | 4.0% |
| misses the singing (live sound) | 32.7% | 13.8% | 29.5% |

Gate: no other signal got worse, on the open tracks and on the check tracks.

## What I ask you
Should it go into the main analyser, on the branch `january`?

## What this result does not tell you
- More than half of the score's rise comes from Flashback, which has 5 seconds of singing. Without that song the rise is 1.5 points, not 3.2. The two rates above do not have this problem for missed singing: Flashback is left out there.
- Sugar gets worse (yes with nobody singing 2 to 7% with live sound), and so does Nightcall a little.
- The answer changes a little more often: 17 times a minute, 15 today.
- Nobody has listened to the moments that changed.
