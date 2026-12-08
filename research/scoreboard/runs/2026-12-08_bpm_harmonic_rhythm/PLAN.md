# Plan of run `2026-12-08_bpm_harmonic_rhythm`

Target: `bpm`. Idea from the work list: M14.

Fill this in BEFORE writing code. Keep it short.

## What will change
A candidate subclass of the main analyzer that overrides only `effective_bpm`: the octave judge (`music/TempoOctaveJudge.py`)
still proposes "half", and a veto keeps the fast tempo when the notes say the song is really fast. The veto measures
how the notes change from one fast beat to the next (the work list's guess: the bass changes on every fast beat in fast
rock, at most once per slow beat in a slow song). The beats are not touched.

## What result is expected
On the open tracks, Piece of My Heart back from 21 toward 68 and Message In A Bottle from 86 toward 100, with Come
Together (60) and Sucker for Pain (86) kept: about 77.4 -> 83 at best. Looked at offline first (recording of the open
tracks, `tune_rhythm.py`), because the previous run found nothing in the drum streams.

## How I will know it failed
Under +1 point on the open tracks in the offline replay, or a gain bought only by moving the two songs it was tuned to
separate; or a measure that needs a signal the analyzer does not have (then the run stops: locked file).

## What it could break
Only `bpm` is changed (through `effective_bpm`). `bar_position` reads the octave judge's decision on the songs it halves
(8-beat count), so it could move if the candidate changed that decision; the plan leaves the judge's own `half` as is.
