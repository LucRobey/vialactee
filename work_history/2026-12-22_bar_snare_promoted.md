# 2026-12-22 A bright kick is no longer a snare in the bar count, promoted

> **Date:** 2026-12-22  
> **Session ID:** lab agent (same session as the M31 cycle)  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Move the rule of run `2026-12-22_bar_snare_without_low` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one, on main (the owner asked for it)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The M31 cycle ([log](2026-12-22_music_lab_cycle_bar_snare.md)). The owner, 2026-12-22: "yes", to the main analyser,
  the commit and the push to main.

## 2. Changes Made

* **[MODIFY]** [`music/BarPositionSignal.py`](../music/BarPositionSignal.py): `LOW_OFF`, `SNARE_LIMIT` in the snare evidence.
* **[MODIFY]** [`tests/test_bar_position_signal.py`](../tests/test_bar_position_signal.py): the same bright hit, alone and with a low hit.
* **[MODIFY]** the model file is now an empty subclass (`candidate_as_graded.py` in the run folder keeps the code).
* **[MODIFY]** `rhythm_engine.md`, `audio_pipeline.md`, `music_analyzer_contract.md`, the scoreboard and the lab records.

## 3. Verification & Testing

* Scoreboard on 20 songs: `bar_position` 77.6 -> 80.0; every signal of every song equal to the graded candidate.
* Tests: all pass except four. Two in `tests/governance/test_docs_parity.py`, from the uncommitted
  `docs/ideas/core_model_reports/` (in a clean copy one remains: `docs/README.md` links to `archive/playground/`, absent from git).
  `test_transition_isolation.py`, because it scans a script in another worktree under `.claude/worktrees/`.
  `test_axiom_01_frame_execution_time` (0.20 ms a frame) passes or fails from run to run on the busy PC: failed 3 of 5 on
  158e2fd, 1 of 5 on b9bdff3 and 1 of 5 with this change.

## 4. Open Items

* [ ] Raspberry Pi cost not measured. Roadgame is still one beat late from 113 to 133 s.
