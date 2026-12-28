# Plan of run `2026-12-28_layers_count`

Targets: `layers` (how many of the four families play: drums, bass, voice, the other instruments) and `other_present`, which it needs. New line of the work list: M44.

Why these: a light can open more of the chandelier as more musicians play. `cymbal` was looked at first and set aside: the two tools confirm 138 of ADTOF's 1,875 cymbals as ringing metal, and the check songs hold about 70 usable ones, most in one song (`cymbal_network.py`, `cymbal_ring.py`). `riser` has one weak measurement for truth.

What "correct" means:
- `other_present`: as for the bass, the average of "right while they play" and "right while they do not", where Demucs and Open-Unmix agree, on songs with 5 s of both.
- `layers`: share of the time with exactly the right number, only while the two tools agree on all four families, on songs where that is a quarter of the time or more. The truth is the count of the four `*_present` lanes, with the owner's corrections (drums play when the kick plays), not the old `curves.layers`, which has none. Being one off counts as wrong; the share within one is given too.

## What will change
`LayersCountAudioAnalyzer` fills both slots: `other_present` from the mean of `other_level` over 1 s with two limits, `layers` as the count of the four signals.

## What result is expected
On the open songs: `other_present` 86, `layers` 74 (always the commonest number: 57). The four signals learned or were tuned on these songs, so the check will be lower: 80 and 65.

## How I will know it failed
On the check songs: `other_present` under 75, or `layers` not 8 points above always saying the commonest number of each song.

## What it could break
Nothing: it only writes empty slots.

## Written before the check
Two networks trained for the four families at once, on 59 songs, did no better than the count (57 and 61 against 68 for the first version of the count; averaged with it and smoothed, 68 and 69). A window of 2 s gives one point more and makes live sound a second late: 1 s kept. Holding a new number before saying it only lowers the score.
