# 2026-12-22 Music lab cycle: the level of the drums

> **Date:** 2026-12-22  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** A second opinion in the truth for the drum level, then one cycle on `drums_level` and `drums_present` (work list M33).  
> **Status:** COMPLETED (`drums_level` then promoted)  
> **Commits:** one, on main, together with the promotion of `drums_level`  
> **Skills Used:** `music-cycle`, `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

The owner's "go" of 2026-12-22 for `band_sub`, then the two drum slots, whose truth came from one separation tool.

## 2. Changes Made

* **Truth work, before the run:** [`measures.py`](../research/truth/measures.py) and `build_truth.py` add `stem_drums_db_2` and `drums_agree`; the 20 truth files were rebuilt. Compared with the
  files before: no old value changed. [`scoreboard.py`](../research/scoreboard/scoreboard.py) grades `drums_level` where the tools agree (one entry in `AGREED_CURVES`).
* **[NEW]** [`DrumsLevelAudioAnalyzer.py`](../research/experiments/models/DrumsLevelAudioAnalyzer.py), [its tests](../research/tests/test_candidate_drums_level.py), [the run folder](../research/scoreboard/runs/2026-12-22_drums_level_rises/FINDINGS.md).
* **[MODIFY]** `BACKLOG.md` (M33, M34), one question in `OWNER_QUESTIONS.md`.

## 3. Verification & Testing

* `drums_level` 74.6 open, 78.0 check. `drums_present` 77.2 open, 71.8 check, on one tool's truth, not proposed. Gate passed.
* Tests: `tests` 483, `tests/transitions` 189 and `research/tests` 246 pass. Three failures: two in `test_docs_parity.py` (mostly the uncommitted
  `docs/ideas/core_model_reports/`), and `test_axiom_01_frame_execution_time`, a speed limit on the modes that already failed now and then before this work.
