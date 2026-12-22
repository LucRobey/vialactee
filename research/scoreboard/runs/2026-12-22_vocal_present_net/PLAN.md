# Plan of run `2026-12-22_vocal_present_net`

Target: `vocal_present` (M39). The owner, 2026-12-22: knowing whether someone sings matters more than the level of the voice, and the worst mistake is a voice reported where there is none.

Before this plan, and outside the lab run: the grading rule was changed (only the moments where Demucs and Open-Unmix give the same answer count), 49 songs outside the truth were
separated (three extracts of 32 s each), and networks were compared on the ten open songs, each predicted without having been learned (`learn.py`, `learn2.py`).

## What will change
A candidate `VocalPresentAudioAnalyzer`: a small network with memory (48 values) that reads the shape of the 32 bands 20 times a second. No change to the front end.

## What result is expected
Cost of a song = (2 x wrongly on + missed) / 3. Open songs left out of the learning, in real time: wrongly on 6.7%, missed 14%, about half a second to switch.
The grade on the open songs will read better, because the final network learned from them: only the check counts.

## How I will know it failed
On the check songs: wrongly on above 10% on average, or above 25% on any song, or missed above 30%.

## What it could break
Nothing it computes is read by the analyzer.
