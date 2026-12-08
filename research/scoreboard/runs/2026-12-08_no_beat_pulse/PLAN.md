# Plan of run `2026-12-08_no_beat_pulse`

Target: `no_beat`. Idea from the work list: M11.

Fill this in BEFORE writing code. Keep it short.

## What will change
`research/experiments/models/AttackNoBeatAudioAnalyzer.py` replaces the analyzer's `BandKickSignals` with a subclass whose
only change is the raw "no beat" answer: no kick for 2 s AND (the tempo judge unsure, as today, OR the low end has almost
no attack: the rise of the kick stream over ±1 s is under 8% of the level of the three lowest bands). Every other slot of
`BandKickSignals` (kick, kick_present, band levels) is computed by the same code as production.

## What result is expected
About 93 on the open tracks (production 86.2), from an offline replay of the rule on a capture of the open tracks
(`tune_no_beat_pulse.py fine`): Sucker for Pain's piano intro 52 -> 92 and Plastic People 81 -> 97, because the measure is
low wherever the low end holds notes without drum attacks, whatever the volume.

## How I will know it failed
Under 89 on the open tracks, or under production on the check tracks (87.8), or the gate fails. Also measured by hand:
"no beat" said by mistake on the open songs that have no stretch (Come Together 1% -> 9% in the replay); over 15% would drop it.

## What it could break
Only `no_beat` changes; nothing else reads it inside the analyzer. The gate watches every other signal.
