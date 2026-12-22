# Plan of run `2026-12-22_other_level_mid`

Target: `other_level`. Idea from the work list: M37.

The offline replays (`tune.py`, `tune2.py`, `tune3.py`, open songs only) were made before this plan.

## What will change
A candidate `OtherLevelAudioAnalyzer` fills the empty slot `other_level` (guitars, synths, keyboards) with the level of bands 3 to 12
(about 280 to 1740 Hz). In each band it keeps the smallest value of the last 9 ticks (0.15 s): a held note stays, a drum hit goes. It reads the
bands the front end already gives, so `music/AudioIngestion.py` does not change.

## What result is expected
About 64 on the open songs (the replay says 64). `band_mid` gives 51 there. The second separation tool reaches 93.

## How I will know it failed
Under 58 on the open songs, or any other signal moving. If the check falls under `band_mid`'s own score, the idea is dropped.

## What it could break
Nothing it computes is read by the analyzer. A voice sits in the same bands: it is expected to be heard as an instrument.
