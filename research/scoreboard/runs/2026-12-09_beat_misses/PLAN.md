# Plan of run `2026-12-09_beat_misses`

Target: `beat`. Idea from the work list: M29.

## What will change
First, offline only: every checked truth beat production misses on the open songs (7% of them) is sorted by why
(`misses.py`): no beat of ours anywhere near it (skipped, by the M20 halving or a gap), ours nearby but more than 50 ms
off (misplaced), at the start of the song or at the edge of a no-beat stretch, and whether the onsets show a hit there.
A candidate follows only for a cause that is both large and fixable, and the owner sees the diagnosis first.

## What result is expected
No score yet. Expected: the misses cluster on a few songs and a few causes (the M20 halving on Piece of My Heart, the
start of songs, misplaced beats on Genesis and Plastic People).

## How I will know it failed
If no single cause holds at least a quarter of the misses, or the largest fixable cause is worth under 1 point of
`beat` in an offline replay with oracle fixes, the study is written up and closed with no candidate.

## Candidate (written after the diagnosis and the owner's "try it", before any grade)
`HatKickHalfAudioAnalyzer`: M20 chooses the half of the doubled beats on hats x kick instead of hats alone. Expected on
the open songs: `beat` 93.6 -> 94.6 (Come Together 84 -> 93, nothing else moves). Failed if the gain is under 0.5 open,
if any check-set score falls, or if the gate fails. The owner approved a "react in 4 beats" version; the recording
showed its cause was wrong (the count does not slip) and it replays worse (93.0), so it is replaced.

## What it could break
Nothing in this step (offline). A later candidate adding beats could add false beats; "beats found" and "right" are
reported next to F1.
