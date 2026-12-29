# Plan of run `2026-12-29_strict_present`

Target: `vocal_present`. New line of the work list: M53. It follows run `2026-12-29_strict_ear`: the network that is strict about false voices also answers "is there a voice?", and does it well. The owner: a voice reported where there is none is the worst mistake.

What "correct" means: yes less often where neither separation tool hears a voice, without missing more of the singing.

## What will change
`research/experiments/models/StrictPresentAudioAnalyzer.py` (formula at its head). No new network and no new learning: the strict ear and the voice level, already computed for `vocal_level`, vote with today's two networks. `layers` counts `vocal_present`, so it moves too.

## What was found first (`vote2.py` to `vote5.py`)
Songs judged by networks that never heard them, 49 folder songs / 10 open songs, heard as with live sound. "Missed" is the share of the singing answered no, "false" the share of the time without a voice answered yes.

| | missed | false | changes a minute |
|---|---|---|---|
| today | 19.3 / 13.7% | 6.9 / 5.5% | 21 / 15 |
| today, limit raised to 6% false | 21.1 / 15.2% | 6.0 / 4.9% | |
| with the ordinary ear, about 6% false (run `2026-12-29_false_voices`) | 19.3 / 15.4% | 5.9 / 3.9% | |
| with the strict ear | 17.7 / 13.8% | 6.0 / 4.5% | |
| with the strict ear and the level, one limit | 16.3 / 13.6% | 6.0 / 4.4% | 26 / 20 |
| **the same, two limits 0.5 apart** | 17.1 / 14.2% | 6.0 / 4.5% | 23 / 18 |

At the same false rate, 35 of the folder songs miss less than today and 2 miss more. All weights around the chosen ones give about the same (`vote3.py`), so they were not tuned finely.

A part of the gain is speed: the ears learned to answer 0.2 s late and today's two networks 0.3 s. Made to wait 0.1 s, the new vote loses its gain in missed singing (`vote5.py`). With live sound that speed is real.

## What result is expected (written before the check)
Check songs, as with live sound: false 4.7% to about 4%, missed 32.7% to about 31%. Official score 80.4 to about 81. `layers` hardly moves.

## How I will know it failed
False voices with live sound above 4.3%, or missed singing above 33.7%, or the official score under today's (80.4).

## What it could break
`layers` (it counts `vocal_present`), and more changes a minute. The earlier runs of the day also read the check songs; nothing here was chosen from them.
