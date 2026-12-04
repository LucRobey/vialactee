# Proposal to the owner: `beat` (run `2026-12-04_beat_lookahead`, 2026-12-04)

The run was first closed as archived: `beat` passed its check, but `bar_position`, which counts the beats, lost more
than a point on the check tracks, so the gate failed and the tool refused a proposal. The owner then answered
(2026-12-04): "first the most important thing is the beat. So if we have a better beat now, we promote it ... Then
we'll take care of bar position." The run was turned into this proposal by hand (`cycle close` does not reopen a closed
run). Nothing was graded again; the check record is kept as it was.

## What is proposed
The beats the lights receive are planned on the hits of the music while the audio arrives, 5 s before the speakers,
instead of being ticked by a flywheel that drifts around the beat. Each beat sits on the rise of the sound, the tempo
is kept steady, and the next beat is known in advance, so the phase the modes read reaches 1 exactly on it. The tempo
number (`bpm`) is unchanged.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `beat` | 85.0 | 90.3 | 90.7 |
| `bar_position` (gate) | 65.9 | 57.7 (production 49.8) | 62.0 |

`beat`: finds 97% to 98% of the beats, 86% of what it reports is a real beat (production 83% to 91% and 72% to 81%).
Every one of the 20 songs is better or equal. Gate: failed on the check tracks for `bar_position` only; every other
signal identical.

## What this result does not tell you
- `bar_position` loses on Nobody Rules the Streets (85 -> 47) with beats as good as before; why is not known (M19).
- The four slow songs heard at double speed stay at 65 to 71: every beat found, half of ours false (M20).
- Beats keep coming in silence and breaks, as before; the grading does not count them.
- Cost: +0.14 ms per listener step on the PC; not measured on the Raspberry Pi. Nobody has watched it on the lights.
