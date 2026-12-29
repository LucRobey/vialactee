# Plan of run `2026-12-29_family_ear`

Targets: `vocal_level`, `bass_present`, and `layers`, which counts the second. New line of the work list: M50 (the owner asked for the four weakest signals on 2026-12-28).

What "correct" means: as the scoreboard grades them: the level follows Demucs' voice (correlation), the bass answer is right where Demucs and Open-Unmix agree, the count is exact where they agree on all four families.

## What will change
One small network with memory learns bass, voice, other instruments, drums and the level of the voice together, from 142 songs outside the check songs (49 of the folder, 93 of Jamendo, separated for this run by `family_songs.py`) and the ten open ones. Two pieces are often played over each other while it learns.
- `vocal_level` becomes its fifth answer.
- `bass_present` keeps today's rule on the level of the low notes, and the network's opinion moves it a little (0.03 per unit).
- `layers` stays the count of the four answers.

## What result is expected (written before the check)
Open songs, each by a network that never heard it: voice level 86 (82 for today's, whose patterns had heard them), bass 84 (81 for the rule), `layers` 66 (64). On the check songs, a little less than those gains: voice level 73 to 76 (70 today), bass 86 to 88 (86.5), `layers` 61 to 63 (60.8).

The scores of OPEN.md flatter: the final network learned from the open songs.

## How I will know it failed
Each target is judged alone: it is proposed only if it is above today's on the check songs. A drop of any other signal stops the run.

## Added after the open songs, before the check
`layers` with the new bass: 77.2 against 74.1 on the eight open songs where both tools agree enough to grade; the official mean falls (67.2 to 66.5) because of Piece of My Heart, graded on one tool. Letting the network count too gives 78.4 at best: not worth a second rule.
