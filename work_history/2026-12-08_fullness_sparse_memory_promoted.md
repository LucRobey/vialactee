# [2026-12-08] Fullness memory read 4 times a second, promoted

> **Date:** 2026-12-08  
> **Session ID:** lab agent (same session as the M12 cycle)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Move the sparse memory of run `2026-12-08_fullness_sparse_memory` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** none (not asked)  
> **Skills Used:** `vialactee-research-manager` (section 5, promoting an approved music result)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The M12 cycle ([log](2026-12-08_music_lab_cycle_fullness_sparse_memory.md)): `fullness` 93.1 = 93.1 on the open
  tracks, 87.6 against 87.7 on the check tracks, gate passed; the signal 41 -> 27 µs per tick on the PC.
* The owner (2026-12-08): "Yes, promote it". Recorded with `cycle decide ... --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[MODIFY]** [`music/FullnessSignal.py`](../music/FullnessSignal.py): new constant `LEARN_EVERY` = 15. `_learn`
  adds each heard tick's levels to the memory as before, but fades it (by the time gathered since) and reads the
  usual levels only on the first heard tick and then every 15 heard ticks. Two new counters reset in `reset()`.
  Nothing else changed.

### Tests
* **[MODIFY]** `research/tests/test_candidate_sparse_fullness.py`: now tests the production code (slot None before the
  speakers, values in [0, 1], the memory read on the first heard tick then every 15).
* `tests/test_fullness_signal.py` (memory test of AXIOM-02) passes unchanged.

### Lab records
* **[NEW]** `runs/2026-12-08_fullness_sparse_memory/candidate_as_graded.py`; the model file is now an empty subclass.
  `bench_fullness.py` imports the code as graded.
* **[MODIFY]** the run's `run.json` (approved), `BACKLOG.md` (M12 done), `STATUS.md`, `INBOX.md`, `scores.json`
  rebuilt by their tools. `SCOREBOARD.md` rebuilt, unchanged at its rounding.

### Documentation
* No change: the contract, `docs/architecture/audio_pipeline.md` and the DSP skill describe what `fullness` measures,
  not how often its memory is read; the module's docstring now says it.

---

## 3. Verification & Testing

* `.venv/Scripts/python.exe -m pytest -q`: 960 passed, 5 deselected, 513 subtests passed.
* `research.scoreboard.scoreboard`: only `fullness` moved (in both models built on the main analyzer), and on all 20
  songs it equals the candidate's score in the run (largest gap 0.04 point).
* `research.guard check music` names `music/FullnessSignal.py` and `scores.json`: expected for a promotion.

---

## 4. Pitfalls & Lessons Learned

* None new.

---

## 5. Open Items & Next Steps

* [ ] Raspberry Pi cost not measured (on the PC: the signal 41 -> 27 µs per tick, the whole step -4%).
* [ ] The rest of the signal (12 µs arriving, 9 µs writing) could be cheaper; not part of this idea.
