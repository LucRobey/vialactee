# [2026-12-08] Music lab cycle: fullness memory read 4 times a second (M12)

> **Date:** 2026-12-08  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Work list M12, asked by the owner the same day ("Yes, take M12"): make `fullness` cheaper by reading its memory of heard levels a few times a second.  
> **Status:** COMPLETED (proposal waiting for the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The owner answered "Yes, take M12" after the M14 run. `fullness` was the heaviest recent signal (46 µs a tick on the PC in run `2026-11-30_fullness_bands`).

---

## 2. Changes Made

### Candidate
* **[NEW]** `research/experiments/models/SparseFullnessAudioAnalyzer.py`: `SparseFullnessSignal` (subclass of `music/FullnessSignal.py`) adds each tick's levels to the memory but fades it and reads the usual levels every 15 heard ticks; the analyzer subclass swaps it in.
* **[NEW]** `research/tests/test_candidate_sparse_fullness.py`: slot None before the speakers, values in [0, 1], same values as production on steady bands.

### Run folder
* **[NEW]** `research/scoreboard/runs/2026-12-08_fullness_sparse_memory/`: `PLAN.md`, `bench_fullness.py` (cost and agreement offline, reuses the band recordings of run `2026-12-08_bpm_harmonic_rhythm`), `OPEN.md`, `CHECK.md`, `TRACKS.md`, `TRACKS_fullness.png`, `FINDINGS.md`, `PROPOSAL.md`.

### Work list
* **[MODIFY]** `research/scoreboard/BACKLOG.md`: M12 proposed.

---

## 3. Verification & Testing

* `cycle grade`: fullness 93.1 = production 93.1 on the open tracks, gate passed, whole step 0.585 -> 0.562 ms.
* `cycle check`: 87.6 against production 87.7, gate passed.
* `bench_fullness.py`: signal 40.9 -> 27.3 µs per tick (memory 22 -> 7), value within 0.0001 on average.
* `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance`: 296 passed, 165 subtests passed.
* `.venv/Scripts/python.exe -m research.guard check music`: OK.

---

## 4. Architecture Decisions & Trade-offs

* Kept adding every tick's levels to the memory; only the fade and the reading are spaced out, so no heard moment is lost.
* Did not touch the other parts of the signal (arrival 12 µs, slot 9 µs): not part of the idea.

---

## 5. Pitfalls & Lessons Learned

* Once the reading is spaced out, the read interval no longer matters for cost (every 6 to 30 ticks: 27 µs): what is left is per-tick work outside the memory.

---

## 6. Open Items & Next Steps

* [ ] Owner: promote into `music/FullnessSignal.py`?
* [ ] Next open lines: M16, M17, M20, M21 (bass chroma for the tempo, approved to try).
