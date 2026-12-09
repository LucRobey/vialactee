# [2026-12-09] The change of notes in the bar count, promoted

> **Date:** 2026-12-09  
> **Session ID:** lab agent (same session as the M28 cycle)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Move the rule of run `2026-12-09_bar_profile` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one, on main (the owner asked for it)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The M28 cycle ([log](2026-12-09_music_lab_cycle_bar_profile.md)): `bar_position` 67.6 -> 71.1 open, 72.4 -> 81.7 check,
  gate passed. The owner (2026-12-09): "Yes, promote it".

## 2. Changes Made

* **[MODIFY]** [`music/BarPositionSignal.py`](../music/BarPositionSignal.py): the change of the 12 notes over two beats
  before and after a beat counts for beat 1 against beat 3 (`W_NOTES`, `NOTE_BEATS`); `update()` takes the notes as an
  optional argument, `update_from()` reads `ingestion.chroma_values`.
* **[MODIFY]** [`tests/test_bar_position_signal.py`](../tests/test_bar_position_signal.py): the notes alone place beat 1
  (checked to fail without the rule), silent or missing notes, reset, memory.
* **[MODIFY]** the model file is now an empty subclass (`runs/2026-12-09_bar_profile/candidate_as_graded.py` keeps the code).
* **[MODIFY]** lab records and docs: `rhythm_engine.md`, `audio_pipeline.md`, `music_analyzer_contract.md`, the DSP and
  mode-creator skills.

## 3. Verification & Testing

* Scoreboard on 20 songs: `bar_position` 70.0 -> 76.4, equal to the graded run on every song; no other signal moved.
* `.venv/Scripts/python.exe -m pytest -q`: 981 passed.

## 4. Pitfalls & Lessons Learned

* With a look-ahead of 1 s the two beats after are not heard yet and the rule stays out: it needs about 1.5 s or more
  at 120 BPM. The installation has 5 s.
* The memory test measures loop integers of the old look-ahead loop once the look-ahead is long enough to run it (0 to
  2.5 kB, not growing over 4 800 ticks): its limit went from 512 to 4096 bytes.
* `runs/2026-12-09_bar_profile/exact.py` subclasses the candidate as graded: it needs `candidate_as_graded.py` and the
  production file of before this change to run again.

## 5. Open Items & Next Steps

* [ ] Raspberry Pi cost not measured.
* [ ] M30: Roadgame, Genesis, a weight that drops when the notes say nothing.
