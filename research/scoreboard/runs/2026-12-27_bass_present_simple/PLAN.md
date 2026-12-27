# Plan of run `2026-12-27_bass_present_simple`

Target: `bass_present`. Idea from the work list: M42. What "correct" means is unchanged from run `2026-12-27_bass_present_level`.

## What will change
The candidate `BassPresentAudioAnalyzer` becomes the simple rule: the mean of `bass_level` over 0.5 s, on above 0.54, off below 0.42. No network. The two thresholds were chosen on the 49 folder songs and the ten open songs (`simple.py` of the run before): they halve the switches at the same score.

## What result is expected
About 81 on the open songs, 86 on the check songs, with fewer switches than one threshold.

## How I will know it failed
Check songs: under 75, or more than 25% wrongly on, or more than twice the switches of the truth.

## What it could break
Nothing: it only writes an empty slot. The gate checks the others.

Said beforehand: the check songs are no longer blind for this signal. The run before read, on them, the same rule with one threshold at 0.48 (86.5, 20.1% wrongly on, 7.0% missed). Nothing was chosen from that except to drop the network, as its plan said.
