# Plan of run `2026-12-25_snare_net`

Target: `snare`, empty today. Idea from the work list: M40.

## What will change
A small network with memory (48 cells) reads the 32 bands the analyser already has, 60 times a second, and says when a snare or a clap is hit. It learned from what the drum tool ADTOF says on 142 songs outside the 20 (songs of the folder and Jamendo), nothing from the 20. The threshold, the delay and the size were chosen on the ten open songs, before this plan, by a replay outside the analyser (`judge.py`, `ens.py`).

The truth changes with it: a snare may grade when ADTOF and DrumSep, a second tool built by other people, both hear it. A hit only one of them hears counts for nothing. A song where they agree on less than half (18) is not graded.

## What result is expected
About 86 on the open songs (finds 92% of the snares, 83% of what it reports is one), as in the replay. Against 39 for the drum label on each beat, the closest thing the analyser has.

## How I will know it failed
- Under 75 on the open songs in the real analyser: the replay was wrong.
- On the check songs, under 70, or more than 10 points under the open songs.
- Any other signal moves (the gate).

## What it could break
Nothing else reads it. Cost: a few tens of microseconds a tick.

## Said beforehand
- The learning tool (ADTOF) is one of the two judges, so the network may share its mistakes; DrumSep limits this.
- The limits of DrumSep's hits were chosen on its agreement with ADTOF over all 20 songs, check songs included. No detector was run on a check song.
- The hit is known about 80 ms after it is heard. With the look-ahead it is written at the right instant; without it, it comes that late.
