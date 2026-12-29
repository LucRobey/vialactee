# Plan of run `2026-12-29_bar_position_live`

Target: `bar_position`. New line of the work list: M49. The owner asked on 2026-12-29 (their time) to improve `bar_position`, `vocal_level`, `bass_present` and `layers`; the look-ahead is to be dropped.

What "correct" means: the right number at each checked beat of the truth, as the scoreboard grades it, but with no look-ahead (`live.py`). With the look-ahead nothing may change.

## What was found first
With live sound the count is right 25.1% of the time, chance: a beat is measured from the sound up to two beats after it, which has not been heard yet, so it was never measured.

## What will change
A beat that cannot be measured yet waits, and its evidence is added later, moved on by the positions counted since.

## What result is expected
Replay of the open songs: 74.8 (76.7 with 5 s of look-ahead). In the real analyser, open songs, written before the check: 74.1. Check songs: 75 to 85.

## How I will know it failed
Under 65 live on the check songs, or any change with the look-ahead.

## Also tried, open songs, left out
A network that hears the first beat of a bar, learned from Beat This on the 142 other songs (`downbeat_net.py`, three of them). Alone 35 to 53. Added to the count it helps Roadgame (80 to 93), You Know I'm No Good (91 to 100) and Sweet Child O' Mine (90 to 95), and ruins Genesis (45 to 10) and Plastic People (89 to 55): 75.3 at best against 76.7.
