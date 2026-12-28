# Plan of run `2026-12-28_tom_net`

Target: `tom`. New line of the work list: M48.
"Correct": within 50 ms of a tom that ADTOF finds in the mix and in the drum stem and that LarsNet hears too. 560 such hits in the open songs, 497 of them in Come Together: the figure that counts is the pooled F1 without Come Together (03).
Tried on the open songs only: the tom answer of nine networks (`../2026-12-28_cymbal_net/score.py`), and filters on it (`filters.py`: the tom must beat the kick, the snare, the hi-hat).
Failed when that figure stays under 40: then no candidate is built and the check songs are not read.
