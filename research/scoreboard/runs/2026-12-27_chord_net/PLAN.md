# Plan of run `2026-12-27_chord_net`

Target: `chord`. Idea from the work list: M43 (new line). Why this one: a colour that follows the harmony would be the most visible of the eight empty variables.

What "correct" means: 24 answers, the major and minor chord on each of the 12 notes, and N (no chord). A richer chord counts as its major or minor one (G#:7 is G#, D:min7 is D:min). Counted only where two tools agree: BTC (a trained network) and `chords_by_notes.py` (no training: the notes heard once the drums are out). They agree 61% of the time; those are the clearer moments, so the score flatters. The score against BTC alone is given too.

## What will change
A candidate `ChordNetAudioAnalyzer` fills the empty slot. 80 bands, one per semitone, 20 times a second; one small network with memory, the same for the 12 roots, looks at the bands from each root up and says "major", "minor" or "none". Learned from what BTC says on 150 songs (49 of the folder, 91 Jamendo, ten open songs), each graded by a network that never heard it.

## What result is expected
Chance (always the commonest chord of the song): about 30%. Simple matching of the notes to 24 patterns: 50 to 60%. The network: 75% on the open songs.

## How I will know it failed
On the check songs: under 65%, or less than 8 points over the simple matching.

## What it could break
Nothing: it only writes an empty slot. The gate checks the others.

## Written before the check
On the open songs: always saying the commonest chord 51 (not 30 as guessed above, because only the clear moments count), the simple matching 62, the networks 80 to 82. Kept: the smallest, 32 values of memory a root, 1000 steps; the chord changes only when another one leads by 0.5, which brings the changes to BTC's rate (35 a minute against 32) for 1.6 points.
The final network learned from the open songs too, so its score there flatters: only the check counts.
