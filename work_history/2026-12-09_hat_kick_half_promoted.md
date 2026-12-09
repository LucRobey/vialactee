# [2026-12-09] The half of the doubled beats chosen on hats and kick, promoted

> **Date:** 2026-12-09  
> **Session ID:** lab agent (same session as the M29 cycle)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Move the rule of run `2026-12-09_beat_misses` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** none (not asked)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The M29 cycle ([log](2026-12-09_music_lab_cycle_beat_misses.md)): `beat` 93.6 -> 94.5 open (all Come Together), 94.9
  -> 94.9 check, gate passed. The owner (2026-12-09): "Yes, promote it".

## 2. Changes Made

* **[MODIFY]** [`music/BeatPlanner.py`](../music/BeatPlanner.py): `_plan()` keeps the low-band rise (bands 0-3) of each
  tick; `_played_half()` adds its log to the high band's. New constant `LOW_N`; one ring created in `__init__`.
* **[MODIFY]** [`tests/test_beat_planner.py`](../tests/test_beat_planner.py): the kick breaks a near tie of the hats; much
  louder hats still win. The existing AXIOM-02 test covers the halving path.
* **[NEW]** `runs/2026-12-09_beat_misses/candidate_as_graded.py`; the model file is now an empty subclass.
* **[MODIFY]** lab records (`run.json`, `BACKLOG.md`, `STATUS.md`, `INBOX.md`, `SCOREBOARD.md`, `scores.json`) and docs:
  `rhythm_engine.md`, `audio_pipeline.md`, `system_overview.md`, `music_analyzer_contract.md`, the DSP skill.

## 3. Verification & Testing

* Scoreboard: `beat` 94 -> 95, equal to the graded run on all 20 songs (largest gap 0.05 point). Only `beat`,
  `bar_position` (70, unchanged on average; Come Together 61 -> 57, Hotel California 53 -> 59) and the beat-tag
  stand-ins moved.
* `.venv/Scripts/python.exe -m pytest -q`: 977 passed.

## 4. Pitfalls & Lessons Learned

* `runs/2026-12-09_beat_misses/record.py` hooks the production rule: recording again now records the new rule, and the
  assertion in `tune.py` (production = hats alone) would then fail.

## 5. Open Items & Next Steps

* [ ] Raspberry Pi cost not measured (one slice sum per tick).
* [ ] Come Together's `bar_position` fell 4 points although its beats are better.
* [ ] Genesis 107-117 s: beats about 96 ms off.
