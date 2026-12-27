# Plan of run `2026-12-27_bass_present_level`

Target: `bass_present`. Idea from the work list: M42 (new line).

What "correct" means: the bass track of the first separation tool plays (the truth's own rule: within 18 dB of the mix, rests of 0.6 s or less filled in), counted only where the second tool says the same. Two numbers: bass reported when there is none, bass missed. I also report the same with rests up to 2 s filled in, because a bass line that breathes is still "playing" for a listener. The truth itself is not changed.

## What will change
A candidate `BassPresentAudioAnalyzer` fills the empty slot from `bass_level`, which production already computes: on when its recent mean is high enough, kept on over a short rest. It uses nothing of the future, because the owner will drop the look-ahead.

## What result is expected
A first look at the open songs (`base.py`, centred windows, so it sees half a second of the future): 83 out of 100, 88 with the longer rests. Without the future I expect about 80.

## How I will know it failed
On the check songs: under 75, or more than 25% wrongly on, or no better than `bass_level` over one fixed threshold.

## What it could break
Nothing: it only writes an empty slot. The gate checks the others.

Said beforehand: I printed for all 20 songs how often the two tools agree and how much bass the truth holds. No signal was compared with the check songs.

## Changed before the check
The simple rule alone gave 80 on the open songs and says bass too often when a guitar or a keyboard plays low. So a small network was learned from 49 more songs (`bass_songs.py`, `learn.py`, `mix.py`, `weight.py`), and the candidate is 35% network and 65% simple rule. Each song graded by a network that never heard it: 87 on the 49 folder songs (simple rule: 80), 79 on the ten open songs (simple rule: 79). The score of the candidate on the open songs is higher than that because its final network learned from them too: only the check counts.

On the check songs it must beat the simple rule alone (mean of `bass_level` over 0.5 s, above 0.48), besides the limits above.
The grading of `bass_present` now counts only the moments where the two tools agree, as for the voice and the drums (`scoreboard.AGREED_PRESENCE`).
Also before the check: the answer turns on above 0 and off below -1.5 instead of one threshold at -0.75 (`steady.py`). Same score, and it switches 5 to 6 times a minute, as the truth does, instead of 10 to 14.
