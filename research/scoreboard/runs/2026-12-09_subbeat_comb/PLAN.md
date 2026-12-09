# Plan of run `2026-12-09_subbeat_comb`

Target: `bpm`. Idea from the work list: M23.

## What will change
`research/experiments/models/SubBeatCombAudioAnalyzer.py`: the main analyzer with a different tempo comb. Today each tempo's comb is +1 near each beat and -1 everywhere else, so a hit on an eighth or a sixteenth note counts against that tempo. The candidate gives the half-beat positions a smaller positive tooth (and, as a variant, the quarter-beat positions a smaller one still), so sub-beat hits stop counting against the tempo. The comb is used by the tempo scout and the dyadic judge; the octave judge (M08) is tried both on the old comb and on the new one. Since the planned beats take the flywheel's period, `beat` moves too.

## What result is expected
Owner's guidance (2026-12-09): sub-beat hits are extra information; never miss a beat; a fast enough tempo is still wanted (the trap: with positive sub-beat teeth, half and quarter tempo gain too). Expected: the doubled slow songs move toward their slow tempo at the source, `bpm` +2 to +5 on the open tracks, and beats found (recall) not lower than production's 93.0% average (the owner's first criterion), F1 `beat` not lower.

## How I will know it failed
Dropped if `bpm` gains less than 1 point on the open tracks, or if beats found fall by more than 1 point on average or by more than 5 on any song, or if the gate fails.

## What it could break
`beat` (the planner's period is the flywheel's tempo), `bar_position` (counts the beats), `no_beat` (uses the tempo judge's confidence), `beat_strength` (read at the beats). Everything else is untouched.
