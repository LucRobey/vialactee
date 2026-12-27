# Plan of run `2026-12-27_hat_net`

Target: `hat`, empty today. Idea from the work list: M41.

## What will change
The network installed for the snare learned five drums at once; only its snare answer is used. `HatNetAudioAnalyzer` also reads its hi-hat answer: 49 more numbers, no second network, nothing learned again. The threshold (0.70) and the shortest gap between two hits (0.07 s) were chosen on the open songs, before this plan, by a replay outside the analyser (`judge.py`).

The truth changes with it: a hi-hat may grade when ADTOF hears it and DrumSep, a second tool, hears metal at the same instant. DrumSep does not tell a hi-hat from a ride or a crash: that part still rests on ADTOF. Come Together and Where Is My Mind keep one tool only (they agree on less than half of those songs).

## What result is expected
About 87 on the nine open songs with checked truth, as in the replay, against at best 69 for a rise of the top bands (ten songs). Come Together has 11 hi-hats and will score near 0, so the mean of the ten will be near 80.

## How I will know it failed
- Under 80 on the nine open songs in the real analyser: the replay was wrong.
- On the check songs, under 70, or more than 10 points under the open songs.
- Any other signal moves (the gate).

## What it could break
Nothing else reads it. Cost: a few microseconds a tick.

## Said beforehand
- ADTOF taught the network and is one of the two judges. DrumSep limits this for "metal was hit", not for "it was a hi-hat".
- DrumSep's limits were chosen on its agreement with ADTOF over all 20 songs, check songs included. No detector was run on a check song.
- Answering on a ride or a crash counts for nothing; `judge.py` also gives a strict score where it is a mistake.
- Known 83 ms after it is heard when there is no look-ahead, like the snare.
