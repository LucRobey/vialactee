# Plan of run `2026-12-09_slow_beats`

Target: `beat`. Idea from the work list: M20.

Fill this in BEFORE writing code. Keep it short.

## What will change
`research/experiments/models/HalfBeatAudioAnalyzer.py`: production's analyzer with a beat planner that, while the
octave judge has said "half" for more than half of the last 15 s and the planned beats run at 140 BPM or faster,
commits only every other planned beat. It keeps the half whose beats have more rise in the high bands (20 to 31, hats
and snares), measured as a running mean over about 16 beats of each half. Nothing else in the planner changes; `bpm`
stays the judge's.

## What result is expected
Offline replay on the open songs (`tune_slow.py replay`, looked at before writing the candidate): 90.3 -> 93.6.
Sucker for Pain 66 -> 98, Come Together 71 -> 83; Piece of My Heart 90 -> 78 (the judge halves this really fast song,
as it already does for `bpm`, which the owner accepted); the other seven songs within a point. On the check songs I
expect Hotel California and Where Is My Mind (doubled slow songs, 71 and 65 today) to gain if the judge halves them.

## How I will know it failed
Under +1 point over production on the check songs (90.7 there), or a grade on the open songs more than 1 point under
the replay's 93.6. And the gate: `bar_position`, which counts these beats, must not lose more than a point.

## What it could break
`bar_position` (counts the beats played, and switches between its four and eight counts from the ratio of the
reported tempo to the rate of the beats played: halved beats should bring it back to the four count), `beat_strength`
is not read at the beats live (no change expected), `bpm` and `no_beat` do not read the planned beats. The gate
watches all of them.
