# Plan of run `2026-11-30_loudness_bands`

Target: `loudness`. Idea from the work list: M03.

## What will change
New candidate `research/experiments/models/BandLoudnessAudioAnalyzer.py`: the main analyzer, unchanged, plus its own
`loudness` (claimed slot). On each tick the power of the 32 bands is summed and turned into dB, put on a fixed scale
(no automatic gain), and written through a delay line when the speakers reach that audio.

## What result is expected
Over 90 on the open tracks (production 67): the truth is the level of the whole mix in dB, measured on a window of the
same length, and the bands cover the same spectrum. The score compares shape only, so the position of the scale barely
matters except where the value is clipped at 0 or 1.

## How I will know it failed
Under 85 on the open tracks, or a score that depends strongly on fitting numbers to the open tracks.

## What it could break
Nothing else should move: only `signals.loudness` is written, and the older levels (`asserved_total_power`) are not
touched. The gate checks it. What the grade cannot see: modes that read `loudness` would see a fixed scale instead of
one that adapts to each song.
