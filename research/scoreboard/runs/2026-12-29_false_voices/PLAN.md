# Plan of run `2026-12-29_false_voices`

Targets: `vocal_level` and `vocal_present`. New line of the work list: M51. The owner said on 2026-12-22 that a voice reported where there is none is the worst mistake, and approved run 2026-12-29_family_ear on 2026-12-29 knowing that this is next.

What "correct" means: less time with a voice reported where neither separation tool hears one (level over 0.3; answer yes), without losing much of the real singing. The official scores must not fall by more than 1 point.

## What was found first
On 49 folder songs, each by networks that never heard it: lowering the level everywhere removes false voices only by losing singing. The two networks of `vocal_present` make other mistakes than the ear, so asking both helps.

| Songs never heard: folder / open | follows | false voice | sung but under 0.15 |
|---|---|---|---|
| `vocal_level` now | 89.1 / 86.5 | 7.8 / 10.6% | 2.3 / 2.4% |
| lowered everywhere by 0.15 | 89.0 / 86.6 | 4.6 / 7.5% | 5.0 / 5.0% |
| **lowered by the two networks** | 87.6 / 85.8 | 3.4 / 2.4% | 4.7 / 4.3% |

| `vocal_present`, songs never heard: folder / open | missed | false |
|---|---|---|
| now, two networks | 19.3 / 13.7% | 6.9 / 5.5% |
| **three networks** | 19.3 / 15.4% | 5.9 / 3.9% |

## What will change
The formulas at the head of `research/experiments/models/FalseVoicesAudioAnalyzer.py`. No new network, no new learning.

## What result is expected (written before the check)
Check songs: `vocal_level` over 0.3 without a voice 5.5% to about 3%, follows 75.9 to 74 to 76. `vocal_present` false 4.7% to about 4%, missed about the same (33%).

## How I will know it failed
False voices of the level above 4.5%, or either official score more than 1 point under today's.

## Changed after the open songs, before the check
The first setting of the level (FROM -1, SOFT 1.5; the table above) lost 3.4 points on the open songs, more than the 1 point allowed. Six settings were graded there. Kept: the one that removes the most false voices within that point, FROM -3, SOFT 1.5.

| `vocal_level` | follows | false voice | sung but under 0.15 |
|---|---|---|---|
| folder songs never heard, now | 89.1 | 7.9% | 2.3% |
| folder songs never heard, kept setting | 89.0 | 5.6% | 3.2% |
| open songs in the analyser, now | 86.7 | 3.9% | 2.7% |
| open songs in the analyser, kept setting | 85.8 | 0.9% | 5.0% |

The networks have learned from the open songs, so the folder songs say more. Expected on the check songs now: false voices of the level 5.5% to about 4%, follows 75 to 76. The limits of failure stay as written above.
