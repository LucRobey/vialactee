# Plan of run `2026-11-29_brightness_bands`

Target: `brightness`. Idea from the work list: M02.

Fill this in BEFORE writing code. Keep it short.

## What will change
`research/experiments/models/BandBrightnessAudioAnalyzer.py`, a subclass of the main analyzer. It computes the
spectral centre (in octaves, weighted by power, as `research/truth/measures.py` does) from the 32 bands, puts it
on a fixed 0 to 1 scale, delays it to speaker time and claims the `brightness` slot. Nothing else changes.

## What result is expected
75 to 90 on the open tracks (production: about 23 there). It is the same measure as the truth, taken from a coarser
spectrum: the weak point is the bass, where one band covers about 20 to 180 Hz. Looked at first: production's
correlation per open track is 0.01 to 0.50, and the truth moves by 0.7 to 1.4 octaves within a song.

## How I will know it failed
Under 70 on the open tracks: the 32 bands would be too coarse, and the idea is dropped.

## What it could break
Only the `brightness` slot is written, and no mode reads it today (searched `modes/`, `core/`). The production
`context.vertical_center` is not touched. Added work per tick: a few multiplications over 32 bands.
