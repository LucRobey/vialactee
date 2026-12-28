# Plan of run `2026-12-28_cymbal_net`

Target: `cymbal`. New line of the work list: M47.

What "correct" means: a crash or a ride heard within 50 ms of a hit that ADTOF finds in the mix and in the drum stem and that LarsNet, a second tool, hears too (`research/truth/third_opinion.py`). 810 such hits in 4 open songs, 71 in 2 check songs (02, 06). A hit only one tool gives is neither right nor wrong. The figure that counts is all songs together (pooled F1).

## What will change
`CymbalNetAudioAnalyzer`: a second small network beside the snare's, 80 cells, learned from ADTOF on the 142 songs outside the 20 (never from LarsNet), with more weight on cymbals and toms and more often on the songs that hold them.

## What was compared (open songs, best threshold; score.py)
| network | answers after | pooled F1 | mean of the songs |
|---|---|---|---|
| the one installed for the snare | 4 ticks | 63 | 60 |
| band4h, larger, same learning | 4 | 69 | 69 |
| a4, a4b (chosen), aimed at cymbals | 4 | 61, 70 | 68, 69 |
| a6 | 6 | 70 | 64 |
| a9 | 9 | 73 | 70 |
| fine notes, both, without aiming | 6 | 51, 60, 62 | 59, 59, 66 |
a9 is 3 better and twice as late (167 ms live): not worth it.

## What result is expected
Open: pooled 70. Check: 60 to 70, on 71 hits only.

## How I will know it failed
Any of: pooled F1 under 50 on the check songs; more than 10 answers a minute that no tool hears over the ten check songs; step time up by more than 10%.

## What it could break
Nothing else: it writes an empty slot. It costs a second network at each tick.
