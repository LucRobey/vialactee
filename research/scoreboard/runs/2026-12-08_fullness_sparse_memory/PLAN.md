# Plan of run `2026-12-08_fullness_sparse_memory`

Target: `fullness`. Idea from the work list: M12 (the owner wants it, 2026-12-08).

Fill this in BEFORE writing code. Keep it short.

## What will change
`research/experiments/models/SparseFullnessAudioAnalyzer.py`: production's model with its `fullness` measured by a
subclass of `music/FullnessSignal.py` whose memory of heard levels is faded and read every 15 heard ticks (4 times a
second) instead of every tick. Each tick still adds its levels to the memory. Nothing else changes.

## What result is expected
The same score within half a point (offline on the open tracks: 91.78 production, 91.77 with a read every 15 ticks;
the value moves by 0.0001 on average, 0.13 at most), and the memory's cost on this PC from 22 to 7 microseconds a
tick (the whole signal from 41 to 27), measured by `bench_fullness.py`.

## How I will know it failed
`fullness` more than 0.5 point under production on the open or the check tracks, or a gain under 10 microseconds a tick.

## What it could break
Nothing else reads the fullness signal's memory; the gate should show every other signal unchanged.
