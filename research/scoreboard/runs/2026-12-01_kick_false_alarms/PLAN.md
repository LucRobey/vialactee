# Plan of run `2026-12-01_kick_false_alarms`

Target: `kick`. Idea from the work list: M10.

## What will change
A new candidate, `research/experiments/models/KickDecayAudioAnalyzer.py`, subclass of the main analyzer, whose kick
finder (a subclass of `music/BandKickSignals.py`) adds one test: a kick must die away. 150 ms after the peak of the
kick stream, the level of the three lowest bands must have fallen to at most 70% of its level at the peak. A bass note
keeps sounding; a kick drum does not. The decision waits 150 ms, which the 5 s look-ahead absorbs; the kick keeps its
time. Every signal built on the kick times changes with it: `kick`, `kick_present`, `no_beat`.

## What result is expected
About 80 on the open tracks (production 75). Measured first on a capture of the open tracks (`tune_kick_fa.py`, its
replay of production is exact): most invented kicks are inside kick passages, on the off-beats (bass notes: Another
One Bites The Dust, Genesis, You Know I'm No Good) or outside them (Sucker for Pain, Roadgame); 150 ms after the peak
real kicks keep a third of their low level, invented ones 70% (a real kick decays more than an invented one 87% of the
time). Replay: 81.6, with 80 to 82 for thresholds 0.6 to 0.8.

## How I will know it failed
Dropped under 79 on the open tracks, or if the check tracks gain less than 2 points over production, or if
`kick_present` or `no_beat` lose more than the gate allows.

## What it could break
`kick_present` and `no_beat` read the same kick times: fewer false kicks should help `kick_present` and could change
`no_beat` (a no-beat stretch is "no kick for 2 s and the tempo judge unsure"). The gate watches both. Missed kicks: a
kick under a sustained bass note may not decay enough and be lost.
