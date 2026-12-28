# Plan of run `2026-12-28_riser_climb`

Target: `riser`. New line of the work list: M45. The owner asked for the last empty variables on 2026-12-28.

What "correct" means: until today the truth was one weak rule on the brightness of the whole mix, which also climbs when the bass stops. The new truth (`research/truth/risers.py`) takes the voice out with two separation models and looks above 300 Hz, by power and by amplitude: a climb counts when all four agree (43 in the 20 songs: 25 open, 18 check). Where only some agree, nothing is graded. Score: whole climbs found and false alarms (F1), in `grade.climb_score`.

## What will change
`RiserClimbAudioAnalyzer`: the middle of the bands above 300 Hz (amplitudes, in octaves), smoothed over 0.3 s; `riser` is on while a straight line through the last 3.5 s rises by more than 0.4 octave and explains more than 75% of the variance.

## What result is expected
Open songs, all climbs together: F1 73 (15 of 25 found, one false alarm in 46 minutes); the same answers moved in time: 16. Best of 288 settings was 79; a middle one of its neighbourhood is taken. Check: 55.

## How I will know it failed
Check songs, all climbs together: F1 under 40, or more than one false alarm in 5 minutes.

## What it could break
Nothing: it only writes an empty slot. It cannot be early: a climb is sure only after about 3.5 s.

## Written before the check
The real analyser on the open songs: F1 70 (16 of 25, 5 false alarms in 46 minutes; by chance 13). 36 settings tried around it (settings.py) score 62 on average for the same window or smoothing; kept as planned.
