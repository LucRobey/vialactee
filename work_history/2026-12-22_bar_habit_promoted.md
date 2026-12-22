# 2026-12-22 The memory of the bar count, promoted

> **Date:** 2026-12-22  
> **Session ID:** lab agent (same session as the M30 cycle)  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Move the rule of run `2026-12-22_bar_downbeat_memory` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one for the day's work, on the branch `claude/project-thread-ab4f9n` (the owner asked for the commit)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The M30 cycle ([log](2026-12-22_music_lab_cycle_bar_habit.md)). The owner, 2026-12-22: "yes", to the 16-bar memory in
  the main analyser.

## 2. Changes Made

* **[MODIFY]** [`music/BarPositionSignal.py`](../music/BarPositionSignal.py): the habit (`HABIT_BEATS`, `W_HABIT`).
* **[MODIFY]** [`tests/test_bar_position_signal.py`](../tests/test_bar_position_signal.py): the habit carries the count through a misleading passage; reset empties it.
* **[MODIFY]** the model file is now an empty subclass (`candidate_as_graded.py` in the run folder keeps the code).
* **[MODIFY]** `rhythm_engine.md`, `audio_pipeline.md`, `music_analyzer_contract.md`, the scoreboard and the lab records.

## 3. Verification & Testing

* Scoreboard on 20 songs: `bar_position` 76.4 -> 77.6; every signal of every song equal to the graded candidate.
* Tests: all pass except two in `tests/governance/test_docs_parity.py`, which come from the uncommitted
  `docs/ideas/core_model_reports/`.

## 4. Open Items

* [ ] Raspberry Pi cost not measured.
* [ ] `runs/2026-12-22_bar_downbeat_memory/beatlab.py` replays the counter of before this change; its records are in
  `research/scoreboard/output/` (not committed).
