# 2026-12-22 The breakdown, promoted

> **Date:** 2026-12-22  
> **Session ID:** lab agent (same session as the M35 cycle)  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Move `breakdown` of run `2026-12-22_breakdown_kick_gap` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** one, on main, with the truth update and the separation script (the owner asked for it)  
> **Skills Used:** `vialactee-research-manager` (section 5)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The M35 cycle ([log](2026-12-22_music_lab_cycle_breakdown.md)). The owner, 2026-12-22: "yes" to the main analyser, the commit and the push.

## 2. Changes Made

* **[NEW]** [`music/BreakdownSignal.py`](../music/BreakdownSignal.py) and [its tests](../tests/test_breakdown_signal.py).
* **[MODIFY]** `MultiBandOnsetAudioAnalyzer.py` (calls it after the kicks and the loudness), `MusicSignals.py`, `config/music_signals.json`, the contract, `audio_pipeline.md`, `rhythm_engine.md`, `system_overview.md`, the DSP skill, two tests that list the filled slots.
* **[MODIFY]** the model file is now an empty subclass (`candidate_as_graded.py` in the run folder keeps the code).

## 3. Verification & Testing

* Scoreboard on 20 songs: `breakdown` 89 on the 11 songs that have one, song by song as graded; no other signal of any song moved, for both models.
* Cost on the PC: 1.6 microseconds a tick (median).
* Tests: 1,010 pass, 3 fail. Two are in `tests/governance/test_docs_parity.py`, mostly from the uncommitted `docs/ideas/core_model_reports/`. The third is the speed test of the modes (`Extending_waves_mode`): run five times on each version while the computer was busy separating stems, it failed 5 times here and 4 times on the commit before.

## 4. Open Items

* [ ] It uses the look-ahead the owner wants to drop: a replay without it falls from 92 to 82 on the open songs.
* [ ] Pumped Up Kicks: something in the breakdown is taken for a kick.
* [ ] Raspberry Pi cost not measured. Not tested with a microphone.
