# Plan of run `2026-12-22_beat_strength_map`

Target: `beat_strength`. Idea from the work list: M22.

## What will change
`research/experiments/models/MapBeatStrengthAudioAnalyzer.py`: production's `beat_strength` with one constant changed.
A beat whose low rise is 12 dB or more under the song's loud hits reads 0 (today: 20 dB). Full strength stays at 3 dB
under. Measure, reference and window are production's.

## What result is expected
Offline replay on the open songs (`sweep_map.py`, looked at before the candidate): 78.5 against 77.1, +1.4. The best
of the 146 settings swept is -11/-5 dB with 79.9, but most of its gain is Another One Bites The Dust (44 -> 65), whose
truth is nearly constant and so scores noise. Without that song: production 80.7, -11/-5 81.6, -12/-3 82.3. The
one-constant change is therefore chosen, not the top of the table. I expect the grade within 0.3 of the replay.

## How I will know it failed
Less than +0.5 over production on the check songs (78.5 there): dropped. That bar is about a third of the open gain.

## What it could break
Nothing: only the `beat_strength` slot changes. The gate watches the others, which should stay exactly equal.
