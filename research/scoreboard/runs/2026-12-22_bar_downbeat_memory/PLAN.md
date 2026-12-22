# Plan of run `2026-12-22_bar_downbeat_memory`

Target: `bar_position`. Idea from the work list: M30, with a different cause than the one written there.

Looking first (`diagnose.py`, `passages.py`): on Roadgame, Genesis and the end of Message In A Bottle our beats stay in
step with the truth's bars from passage to passage. The count is lost because the tracker changes its mind in a passage
where the clues are weak or misleading, then comes back. Its 1% chance of a jump per beat makes it forget anything older
than a few beats.

## What will change
`research/experiments/models/HabitBarAudioAnalyzer.py`: production's bar counter plus a habit, the mean evidence of each
position over about the last 64 beats, which moves on with the count. Beats, clues and their weights are production's.

## What result is expected
72.8 against 71.1 on the open songs (exact replay, `memory.py`); most of it Message In A Bottle (59 -> 71). Leaving one
song out: 72.3. Without looking ahead, which is where the project is going: 71.6 against 68.5.
Retuning the clue weights too reaches 73.4 but falls to 67.7 when a song is left out, so they are not touched.

## How I will know it failed
Less than +0.5 over production on the check songs (81.7): dropped, whatever the replay without look-ahead says.

## What it could break
Nothing else reads the counter. The gate watches the other signals, which should stay equal.
