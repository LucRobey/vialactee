# Plan of run `2026-12-04_beat_lookahead`

Target: `beat`. Idea from the work list: M18.

## What will change
`research/experiments/models/LookaheadBeatAudioAnalyzer.py`, production plus a beat planner. The beats are no longer the wraps of the phase flywheel: they are planned while the audio arrives, on the onsets (rise of the 32 bands), by a dynamic-programming chain that keeps the tempo steady, then played when the speakers reach them. Its period is production's tempo unless the onsets of the last 10 s are clearly more regular at another, non-octave period. The beat phase the modes read goes from 0 at one planned beat to 1 at the next.

## What result is expected
About 90 on the open tracks (production 76.4), from the offline replay of `tune_beat.py` on a capture of the analyzer: found 97% of the beats, 86% of what it reports real. The gain is spread over Sweet Child O' Mine, Piece of My Heart, You Know I'm No Good (the beats were near but not on the onsets) and Plastic People (production stays locked at 4/3 of the tempo).

## How I will know it failed
Under 82 on the open tracks (production plus 5) or a check score under production's 81 + 3, or a failed gate.

## What it could break
`beat` itself, `bar_position` (counts the beats; it now gets the planned beats and phase), `bpm` (unchanged: production's), `no_beat` and `beat_strength` (do not read the beats). The tag, real/dropped flags and the rhythm salience keep production's rules.
