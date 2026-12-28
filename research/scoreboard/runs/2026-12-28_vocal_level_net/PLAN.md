# Plan of run `2026-12-28_vocal_level_net`

Target: `vocal_level`. Idea from the work list: M38. Why this one of the seven empty variables: a light can swell with the singer, two separation tools give its truth, and 150 songs to learn from are already on this computer. (Crashes would show more, but only about four songs have enough of them to grade.)

What "correct" means: the slot follows the level of the voice that Demucs separates, where Open-Unmix agrees within 6 dB (the existing grade: correlation, 0 to 100, best delay within 1 s). Added, because a correlation does not see it: what the slot reads when no tool hears a voice. The owner's rule is that a voice where there is none is the worst mistake.

## What will change
A candidate `VocalLevelNetAudioAnalyzer` fills the slot with a small network with memory that hears the 120 fine bands already made for `vocal_present`, 20 times a second.

## What result is expected
M38 stands at 69.0 open and 57.9 check with a hand-made voice detector learned on ten songs. Expected: 75 on the open songs, each graded by a network that never heard it.

## How I will know it failed
On the check songs: under 65, or not 5 points above `vocal_present` multiplied by the loudness, which costs nothing.

## What it could break
Nothing: it only writes an empty slot. The gate checks the others.

## Written before the check
- Grading rule added before the candidate was graded: a song with less than 20 s of singing is not graded on the level of the voice, because its truth is only what leaks from the other instruments (Roadgame: never over -45 dB). It leaves out 15, 17, 19 (open) and 16, 18 (check). On those songs what counts is what the slot reads, which should stay near 0; `facts.py` gives it, and the mean without this rule.
- Kept, on the open songs: `shared`, which reads the patterns `vocal_present` already computes. Seven sung songs 83.4, eight with Plastic People 82.1; own patterns 78.3; no patterns 70.0; `vocal_present` x loudness about 62. The patterns had heard the open songs when `vocal_present` was made, so 82 flatters: only the check is clean.
