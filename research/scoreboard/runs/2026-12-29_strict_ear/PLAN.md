# Plan of run `2026-12-29_strict_ear`

Target: `vocal_level`. New line of the work list: M52. It follows run `2026-12-29_false_voices`, dropped because mixing existing answers only moved the balance. The owner: a voice reported where there is none is the worst mistake.

What "correct" means: less time with the level over 0.3 where neither separation tool hears a voice, and the singing followed as well as today.

## The idea
A second network of the same shape as `music/FamilyEar.py`, learned from the same songs, with one change in what it pays for its mistakes on the level v (truth v*, both 0 to 1):

    cost = 5 a (v - v*)^2,   a = 12 where v* < 0.11 (no voice) and v > v*,   a = 1 elsewhere

    vocal_level = mean of the level of the two networks

## What was found first (`equal.py`; songs no network had heard: 49 folder songs / 10 open songs)

| | follows | false voice | sung but under 0.15 |
|---|---|---|---|
| now | 89.1 / 86.5 | 7.8 / 10.6% | 2.3 / 2.4% |
| the strict network alone | 88.7 / 85.5 | 2.8 / 3.7% | 6.2 / 6.7% |
| now, lowered by 0.1 to lose as much singing as the next line | 89.1 / 86.6 | 5.5 / 8.4% | 4.0 / 4.0% |
| **mean of the two, lowered by 0.02** | 89.8 / 87.1 | 3.9 / 5.2% | 4.1 / 4.1% |

At the same loss of singing the mean has fewer false voices and follows better, so it is not only a move of the balance. Averaging two networks of the ordinary kind gives 5.1 / 8.1%, so the penalty matters, not only the averaging. The run uses the plain mean, without the 0.02.

## What result is expected (written before the check)
Check songs: level over 0.3 without a voice 5.5% to about 3%; follows 75.9 to 76 or a little more.

## How I will know it failed
False voices above 4.5%, or the official score more than 1 point under today's (75.9): the limits of the previous run. The check songs were read by that run too, and nothing here was chosen from them.

## Seen on the open songs, before the check
False voices 3.9 to 0.9%, but the score falls from 86.7 to 85.0. Both networks have learned from these songs; graded by networks that had not, the open songs went from 86.5 to about 87. Nothing was changed; the check decides, with the limits above.
