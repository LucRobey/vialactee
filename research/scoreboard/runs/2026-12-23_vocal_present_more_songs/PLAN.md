# Plan of the run on `vocal_present`, more songs to learn from

Target: `vocal_present` (M39), second run. The first one (`2026-12-22_vocal_present_net`) wrongly reported a voice 6% of the time on the check songs and missed 37% of the singing.
The owner approved the download of the Jamendo corpus on 2026-12-23 (93 songs with the voice marked by people, CC BY 4.0).

Before this plan, offline (`learn3.py`, `mix.py`, `compare.txt`): networks compared on 150 songs (49 of the folder, 10 open, 91 Jamendo), each song graded by a network that never
heard it. Size and length of learning change little.

## What will change
The same network of 48 values, learned from 150 songs instead of 59, 2500 steps instead of 1000, and one threshold (+1.5) to turn on and off. Chosen on the 140 songs that are not open songs.

## What result is expected
In real time: missed 25%, wrongly on 8% on songs never heard.

## How I will know it failed
Same bars as the first run, on the check songs: wrongly on above 10% on average or above 25% on any song, or missed above 30%.
The check songs have now been read twice for this signal: only a clear change means something.

## What it could break
Nothing it computes is read by the analyzer.
