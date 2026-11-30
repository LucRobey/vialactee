# Plan of run `2026-11-30_fullness_bands`

Target: `fullness`. Idea from the work list: M04.

## What will change
New candidate `research/experiments/models/BandFullnessAudioAnalyzer.py`: the main analyzer, unchanged, plus a
`fullness` slot. The power of the 32 bands is spread over the truth's 8 octaves (40 Hz to 16 kHz); each octave is
smoothed over 0.5 s and counts as active when it is within about 15 dB of its own usual loud level. That loud level
cannot be the whole song's (the song is not over), so it is estimated from what has been heard, 5 s of future included.

## What result is expected
Over 80 on the open tracks: it is the truth's own recipe. The losses should come from the running loud level (weak in
the first seconds and after a long quiet part) and from the two lowest octaves, which the 32 bands barely separate.

## How I will know it failed
Under 75 on the open tracks. For scale, the plain loudness curve already follows this truth at about 60 (correlation
with `loud_db` on the open tracks, 38 to 82). Also failed if the score hangs on one finely fitted number.

## What it could break
Nothing else should move: only `signals.fullness` is written, which nothing produces today. The gate checks it.
