# Plan of run `2026-12-22_band_sub_level`

Target: `band_sub`. Idea from the work list: M32.

## What will change
A candidate `SubLevelAudioAnalyzer` fills the empty slot `band_sub`: the energy between 20 and 60 Hz of the audio that
has just arrived, in dB, on a fixed scale, written when the speakers play it. The front end has no band that low (its
lowest one runs from 20 to about 185 Hz, centred on 97 Hz), so the candidate computes the four missing frequencies itself, by wrapping
`process_raw_audio` on its own instance. No file of `music/` is touched; at promotion those four values belong in
`music/AudioIngestion.py`, which is the owner's to approve.

## What result is expected
About 98 on the open songs (the offline replay `sweep.py` gives 97.9), against 23 to 88 for the lowest band that exists
today. High because the truth is the same measurement, made offline: this run is about delivering it live and on time.

## How I will know it failed
Under 90, which the three other bands reach or nearly reach with less exact inputs; or any other signal moving at all.

## What it could break
Nothing it computes is read by the analyzer. The cost per tick goes up; to be measured on the PC.
