# 2026-12-22 The narrower scale of `beat_strength`, promoted

> **Date:** 2026-12-22  
> **Session ID:** lab agent (same session as the M22 cycle)  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Move the rule of run `2026-12-22_beat_strength_map` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one for the day's work, on the branch `claude/project-thread-ab4f9n` (the owner asked for the commit)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The M22 cycle ([log](2026-12-22_music_lab_cycle_beat_strength_map.md)). The owner, 2026-12-22: "yes", to putting it in
  the main analyser in place of the proposal of 2026-12-08, which is recorded as refused.

## 2. Changes Made

* **[MODIFY]** [`music/BeatStrengthSignal.py`](../music/BeatStrengthSignal.py): `FLOOR_DB` from -20 to -12.
* **[MODIFY]** [`tests/test_beat_strength_signal.py`](../tests/test_beat_strength_signal.py): 13 dB under reads 0, 7 dB under reads 5/9.
* **[MODIFY]** the model file is now an empty subclass (`candidate_as_graded.py` in the run folder keeps the code).
* **[MODIFY]** `audio_pipeline.md`, `music_analyzer_contract.md`, the scoreboard and the lab records.

## 3. Verification & Testing

* Scoreboard on 20 songs: `beat_strength` 77.7 -> 79.6; every signal of every song equal to the graded candidate.
* Tests: all pass except two in `tests/governance/test_docs_parity.py`, which failed before this change because of the
  uncommitted `docs/ideas/core_model_reports/`.

## 4. Open Items

* [ ] Raspberry Pi cost not measured (one constant changed). No mode reads the signal yet.
