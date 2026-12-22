# Plan of run `2026-12-22_bass_level_low_bands`

Target: `bass_level`. Idea from the work list: M36.

Before this run, as truth work and not as part of it: the levels of the bass, the voice and the other instruments of a second
separation tool (Open-Unmix) were added to the truth with the rule of `drums_level`: checked only where the two tools agree within 6 dB after their usual gap. No existing value changed.

## What will change
A candidate `BassLevelAudioAnalyzer` fills the empty slot `bass_level` with the level of the low end, without what a kick adds: a bass note
is held, a kick dies away, so the smallest value of the last tenth of a second keeps the first and drops the second. It uses nothing from the future.

## What result is expected
`band_bass` follows the truth at 0.47 on the open songs. The replay says 0.55 to 0.62 is within reach. The second tool itself reaches 0.88.

## How I will know it failed
Under 0.52 on the open songs, or any other signal moving.

## What it could break
Nothing it computes is read by the analyzer.
