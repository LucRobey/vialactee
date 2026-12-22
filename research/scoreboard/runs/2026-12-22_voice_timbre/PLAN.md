# Plan of run `2026-12-22_voice_timbre`

Targets: `vocal_level` (M38) and a corrected `other_level` (M37). The owner, 2026-12-22: the voice first, then use it to correct `other_level`.

The offline replays (`separate.py`, `levels.py`, `levels2.py`, `levels3.py`, open songs only, each song predicted from the nine others) were made before this plan.
They tried the pitch idea first: sliding pitch alone tells a voice moment from an instrument moment 74% of the time inside a song (50% is a coin), timbre 80%, all together 88%.

## What will change
A candidate `VoiceTimbreAudioAnalyzer` guesses, from the shape of the 32 bands and how much that shape has moved in the last half second, how many dB the voice is
above or below the instruments. It then shares the held level of the middle bands between the two slots. Weights fitted on the ten open songs. No change to the front end.

## What result is expected
Each song left out in turn: about 67 for `vocal_level` (49 for the plain level of the middle bands) and 67 for `other_level` (64.8 in run `2026-12-22_other_level_mid`). The grade on
the open songs will read higher, because the weights were fitted on them: only the check counts.

## How I will know it failed
On the check songs: `vocal_level` not above the plain level of the middle bands by 5 points, or `other_level` under the 67.8 of the earlier run.

## What it could break
Nothing it computes is read by the analyzer.
