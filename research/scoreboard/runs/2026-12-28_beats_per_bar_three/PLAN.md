# Plan of run `2026-12-28_beats_per_bar_three`

Target: `beats_per_bar`. New line of the work list: M46. The owner asked for the last empty variables on 2026-12-28.

What "correct" means: the 20 songs of the truth are all in four, so a signal stuck on 4 scores 100 there: that score only shows false alarms. The real question is whether it can hear a song in three. Test songs: the other songs of the folder and Jamendo, 163 in all, read by two beat trackers (Beat This, BeatNet; `trackers.py`). In three: Beat This counts 3 beats to the bar, or 6 on 70% of its bars (7 songs so far). In four: both trackers say 4 (107 so far). The rest is not graded. 135 songs were looked at while tuning; those recorded after that are the check.

## What will change
`BeatsPerBarAudioAnalyzer` says 4, or 3 when the accents of the beats look more alike three beats apart than four.

## What result is expected
On the songs looked at (first 150 s of each, features read at the beat): right 61% of the time on the songs in three (24 beats are needed before it can say 3), wrong 1.4% of the time on the songs in four. In the real analyser: 55% and under 3%.

## How I will know it failed
Any of: fewer than 4 of the 7 songs in three found (3 said over a third of the time); more than 5% of the time wrong on the songs in four; under 95 on the check songs of the truth.

## What it could break
Nothing: it only writes an empty slot. `bar_position` still counts to four, also in a song in three.
